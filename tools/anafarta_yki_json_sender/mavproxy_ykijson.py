#!/usr/bin/env python3
"""
{
  "links": [
    {
      "name": "Ubiquiti",
      "status": "UP",
      "quality_pct": 92.4,
      "active_tx": true
    }
  ]
}
"""

from __future__ import annotations

import json
import os
import socket
import time
import traceback
from collections import deque
from pathlib import Path
from typing import Any

from MAVProxy.modules.lib import mp_module


DEFAULT_CONFIG = (
    Path.home()
    / ".config"
    / "anafarta-yki-json"
    / "config.json"
)

PERIOD_DEFAULT = 1.0
WINDOW_DEFAULT = 5.0
STALE_DOWN_DEFAULT = 3.0
RF_STALE_DEFAULT = 3.0


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


class YKIJsonModule(mp_module.MPModule):
    def __init__(self, mpstate):
        super().__init__(
            mpstate,
            "ykijson",
            "ANAFARTA dashboard-compatible YKI JSON sender",
        )

        self.config_path = Path(
            os.environ.get(
                "ANAFARTA_YKI_JSON_CONFIG",
                str(DEFAULT_CONFIG),
            )
        )
        self.config = self._load_config()

        target_cfg = self.config.get("target", {})
        self.target = (
            str(target_cfg.get("host", "192.168.1.60")),
            int(target_cfg.get("port", 14660)),
        )

        self.period = max(
            0.2,
            float(self.config.get("period_s", PERIOD_DEFAULT)),
        )
        self.window = max(
            1.0,
            float(self.config.get("window_s", WINDOW_DEFAULT)),
        )
        self.stale_down_s = max(
            0.5,
            float(self.config.get("down_after_s", STALE_DOWN_DEFAULT)),
        )
        self.rf_stale_s = max(
            0.5,
            float(self.config.get("rf_stale_s", RF_STALE_DEFAULT)),
        )

        self.link_items = list(self.config.get("links", []))
        self.alias_map = self._build_alias_map()

        self.last_pub = 0.0
        self.hist: dict[str, deque] = {}
        self.prev_count: dict[str, int] = {}
        self.last_change: dict[str, float] = {}
        self.object_ids: dict[str, int] = {}

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.error_count = 0

        print(
            "[ykijson] dashboard-compatible JSON -> %s:%d/UDP | %.1fs"
            % (
                self.target[0],
                self.target[1],
                self.period,
            )
        )

    # ------------------------------------------------------------------
    # Configuration / naming
    # ------------------------------------------------------------------

    def _load_config(self) -> dict[str, Any]:
        try:
            with self.config_path.open("r", encoding="utf-8") as handle:
                return json.load(handle)
        except Exception as exc:
            raise RuntimeError(
                "ykijson config okunamadi: %s (%s)"
                % (self.config_path, exc)
            )

    def _build_alias_map(self) -> dict[str, str]:
        result: dict[str, str] = {}

        for item in self.link_items:
            canonical = str(
                item.get(
                    "id",
                    item.get("display_name", "UNKNOWN"),
                )
            )

            values = {
                canonical,
                str(item.get("display_name", "")),
                str(item.get("mavproxy_label", "")),
            }

            values.update(
                str(value)
                for value in item.get("aliases", [])
            )

            for value in values:
                value = value.strip()
                if value:
                    result[value.upper()] = canonical

        return result

    def _canonical_name(self, master) -> str:
        label = str(getattr(master, "label", "") or "")
        address = str(getattr(master, "address", "") or "")

        for candidate in (label, address):
            upper = candidate.upper()

            if upper in self.alias_map:
                return self.alias_map[upper]

            for alias, canonical in self.alias_map.items():
                if alias and alias in upper:
                    return canonical

        return (
            label
            or address
            or "LINK%d"
            % (int(getattr(master, "linknum", 0)) + 1)
        )

    # ------------------------------------------------------------------
    # MAVLink signal helpers — same logic as dashboard linkstats
    # ------------------------------------------------------------------

    @staticmethod
    def _msg_timestamp(msg, fallback=0.0) -> float:
        try:
            timestamp = getattr(msg, "_timestamp", None)
            return (
                float(timestamp)
                if timestamp is not None
                else fallback
            )
        except Exception:
            return fallback

    @staticmethod
    def _latest_message(master, msg_type):
        try:
            return (
                getattr(master, "messages", {})
                or {}
            ).get(msg_type)
        except Exception:
            return None

    @staticmethod
    def _sik_raw_to_dbm(value):
        try:
            value = float(value)

            if value < 0 or value >= 255:
                return None

            return round(
                value / 1.9 - 127.0,
                1,
            )
        except Exception:
            return None

    def _radio_status_fields(self, master, now):
        radio = self._latest_message(
            master,
            "RADIO_STATUS",
        )

        if radio is None:
            return {}

        timestamp = self._msg_timestamp(
            radio,
            fallback=0.0,
        )

        if (
            timestamp <= 0
            or now - timestamp > self.rf_stale_s
        ):
            return {}

        mapping = {
            "rssi_dbm": "rssi",
            "remote_rssi_dbm": "remrssi",
            "noise_dbm": "noise",
            "remote_noise_dbm": "remnoise",
        }

        result = {}

        for output_name, mavlink_name in mapping.items():
            converted = self._sik_raw_to_dbm(
                getattr(
                    radio,
                    mavlink_name,
                    255,
                )
            )

            if converted is not None:
                result[output_name] = converted

        return result

    def _rc_rssi_fields(self, master, now):
        rc = self._latest_message(
            master,
            "RC_CHANNELS",
        )

        if rc is None:
            return {}

        timestamp = self._msg_timestamp(
            rc,
            fallback=0.0,
        )

        if (
            timestamp <= 0
            or now - timestamp > self.rf_stale_s
        ):
            return {}

        try:
            raw = float(
                getattr(rc, "rssi", 255)
            )

            if 0 <= raw < 255:
                return {
                    "rssi_pct": round(
                        100.0 * raw / 254.0,
                        1,
                    )
                }
        except Exception:
            pass

        return {}

    # ------------------------------------------------------------------
    # Per-link statistics
    # ------------------------------------------------------------------

    def _reset_history_if_readded(
        self,
        name: str,
        master,
        now: float,
    ):
        current_id = id(master)

        if self.object_ids.get(name) == current_id:
            return

        self.object_ids[name] = current_id
        self.hist[name] = deque()

        self.prev_count[name] = int(
            getattr(master, "mav_count", 0)
            or 0
        )

        self.last_change[name] = now

    def _collect_one(
        self,
        master,
        now: float,
    ) -> dict[str, Any]:
        name = self._canonical_name(master)

        self._reset_history_if_readded(
            name,
            master,
            now,
        )

        count = int(
            getattr(master, "mav_count", 0)
            or 0
        )
        lost = int(
            getattr(master, "mav_loss", 0)
            or 0
        )

        history = self.hist.setdefault(
            name,
            deque(),
        )

        history.append(
            (
                now,
                count,
                lost,
            )
        )

        while (
            history
            and now - history[0][0] > self.window
        ):
            history.popleft()

        t0, c0, l0 = history[0]

        delta_count = max(
            0,
            count - c0,
        )
        delta_lost = max(
            0,
            lost - l0,
        )

        denominator = (
            delta_count + delta_lost
        )

        loss_pct = (
            100.0
            * delta_lost
            / denominator
            if denominator > 0
            else 0.0
        )

        elapsed = max(
            self.period,
            now - t0,
        )

        packet_rate = (
            delta_count / elapsed
        )

        previous = self.prev_count.get(
            name,
            count,
        )

        if (
            count != previous
            or name not in self.last_change
        ):
            self.last_change[name] = now

        self.prev_count[name] = count

        last_seen = self.last_change.get(
            name,
            now,
        )

        stale_s = max(
            0.0,
            now - last_seen,
        )

        linkerror = bool(
            getattr(
                master,
                "linkerror",
                False,
            )
        )

        delayed = bool(
            getattr(
                master,
                "link_delayed",
                False,
            )
        )

        up = (
            not linkerror
            and stale_s <= self.stale_down_s
        )

        entry: dict[str, Any] = {
            "id": name,
            "enabled": True,
            "up": up,
            "delayed": delayed,
            "loss_pct": round(
                loss_pct,
                1,
            ),
            "pkt_rate": round(
                packet_rate,
                1,
            ),
            "stale_s": round(
                stale_s,
                2,
            ),
            "_last_seen": last_seen,
        }

        if name in (
            "RFD900x",
            "CUAV_P8",
        ):
            entry.update(
                self._radio_status_fields(
                    master,
                    now,
                )
            )

        elif name == "ELRS":
            entry.update(
                self._rc_rssi_fields(
                    master,
                    now,
                )
            )

        return entry

    # ------------------------------------------------------------------
    # Active command TX — same source selection as dashboard
    # ------------------------------------------------------------------

    def _active_command_tx(self):
        masters = list(
            getattr(
                self.mpstate,
                "mav_master",
                [],
            )
            or []
        )

        try:
            mavfwd_link = int(
                getattr(
                    self.mpstate.settings,
                    "mavfwd_link",
                    -1,
                )
            )
        except Exception:
            mavfwd_link = -1

        if 1 <= mavfwd_link <= len(masters):
            connection = masters[
                mavfwd_link - 1
            ]

            return self._canonical_name(
                connection
            )

        try:
            target_sysid = int(
                getattr(
                    self.mpstate.settings,
                    "target_system",
                    -1,
                )
            )

            if target_sysid > 0:
                connection = self.mpstate.master(
                    target_sysid
                )
            else:
                connection = self.mpstate.master()

        except Exception:
            connection = None

        return (
            self._canonical_name(connection)
            if connection is not None
            else None
        )

    # ------------------------------------------------------------------
    # Exact dashboard quality calculation
    # ------------------------------------------------------------------

    def _signal_score(
        self,
        metrics: dict[str, Any],
    ) -> float | None:
        for key in (
            "lq_pct",
            "rssi_pct",
        ):
            if metrics.get(key) is not None:
                try:
                    return clamp(
                        float(metrics[key])
                    )
                except Exception:
                    pass

        values = []

        for key in (
            "rssi_dbm",
            "remote_rssi_dbm",
        ):
            if metrics.get(key) is not None:
                try:
                    values.append(
                        float(metrics[key])
                    )
                except Exception:
                    pass

        if not values:
            return None

        limits = (
            self.config
            .get("quality", {})
            .get("limits", {})
        )

        good = float(
            limits.get(
                "rssi_good_dbm",
                -55.0,
            )
        )
        bad = float(
            limits.get(
                "rssi_bad_dbm",
                -100.0,
            )
        )

        if good <= bad:
            return None

        return clamp(
            100.0
            * (min(values) - bad)
            / (good - bad)
        )

    def _quality(
        self,
        enabled: bool,
        up: bool,
        metrics: dict[str, Any],
    ) -> float:
        if not enabled or not up:
            return 0.0

        quality_cfg = self.config.get(
            "quality",
            {},
        )

        weights = quality_cfg.get(
            "weights",
            {},
        )
        limits = quality_cfg.get(
            "limits",
            {},
        )

        components: dict[str, float] = {}

        try:
            loss = float(
                metrics.get(
                    "loss_pct",
                    0.0,
                )
            )

            components["loss"] = clamp(
                100.0
                * (
                    1.0
                    - loss
                    / max(
                        0.1,
                        float(
                            limits.get(
                                "loss_bad_pct",
                                25.0,
                            )
                        ),
                    )
                )
            )
        except Exception:
            pass

        try:
            # In the GUI system, dashboard receive-age is ~0 immediately after
            # a fresh linkstats packet. Here metrics are calculated and sent in
            # the same cycle, so the equivalent age is zero.
            age = 0.0
            stale = max(
                age,
                float(
                    metrics.get(
                        "stale_s",
                        0.0,
                    )
                    or 0.0
                ),
            )

            components["freshness"] = clamp(
                100.0
                * (
                    1.0
                    - stale
                    / max(
                        0.1,
                        float(
                            limits.get(
                                "stale_bad_s",
                                3.0,
                            )
                        ),
                    )
                )
            )
        except Exception:
            pass

        if metrics.get("delay_ms") is not None:
            try:
                delay = max(
                    0.0,
                    float(
                        metrics["delay_ms"]
                    ),
                )

                components["delay"] = clamp(
                    100.0
                    * (
                        1.0
                        - delay
                        / max(
                            1.0,
                            float(
                                limits.get(
                                    "delay_bad_ms",
                                    1000.0,
                                )
                            ),
                        )
                    )
                )
            except Exception:
                pass

        if metrics.get("rate_pct") is not None:
            try:
                components["rate"] = clamp(
                    float(
                        metrics["rate_pct"]
                    )
                )
            except Exception:
                pass

        signal_score = self._signal_score(
            metrics
        )

        if signal_score is not None:
            components["signal"] = (
                signal_score
            )

        numerator = 0.0
        denominator = 0.0

        for key, value in components.items():
            weight = max(
                0.0,
                float(
                    weights.get(
                        key,
                        0.0,
                    )
                ),
            )

            numerator += weight * value
            denominator += weight

        if denominator <= 0:
            return 100.0

        return round(
            clamp(
                numerator / denominator
            ),
            1,
        )

    # ------------------------------------------------------------------
    # EXACT receiver-compatible JSON payload
    # ------------------------------------------------------------------

    def _build_receiver_payload(
        self,
        now: float,
    ) -> dict[str, Any]:
        masters = list(
            getattr(
                self.mpstate,
                "mav_master",
                [],
            )
            or []
        )

        collected: dict[str, dict[str, Any]] = {}

        for master in masters:
            try:
                entry = self._collect_one(
                    master,
                    now,
                )
                collected[entry["id"]] = entry

            except Exception:
                self.error_count += 1

                if self.error_count <= 5:
                    print(
                        "[ykijson] LINK COLLECT ERROR:"
                    )
                    traceback.print_exc()

        freshest = max(
            [
                float(
                    entry.get(
                        "_last_seen",
                        0.0,
                    )
                )
                for entry in collected.values()
                if entry.get("up")
            ]
            or [0.0]
        )

        max_rate = max(
            [
                float(
                    entry.get(
                        "pkt_rate",
                        0.0,
                    )
                )
                for entry in collected.values()
            ]
            or [0.0]
        )

        for entry in collected.values():
            last_seen = float(
                entry.pop(
                    "_last_seen",
                    0.0,
                )
                or 0.0
            )

            if (
                entry.get("up")
                and freshest > 0
                and last_seen > 0
            ):
                entry["delay_ms"] = int(
                    round(
                        max(
                            0.0,
                            freshest - last_seen,
                        )
                        * 1000.0
                    )
                )

            if max_rate > 0:
                entry["rate_pct"] = round(
                    100.0
                    * float(
                        entry.get(
                            "pkt_rate",
                            0.0,
                        )
                    )
                    / max_rate,
                    1,
                )

        active_tx = self._active_command_tx()

        output_links = []

        # IMPORTANT:
        # Always emit all configured links in the same configured order,
        # matching the dashboard forwarder's behavior.
        for item in self.link_items:
            link_id = str(item["id"])
            display_name = str(
                item.get(
                    "display_name",
                    link_id,
                )
            )

            metrics = collected.get(
                link_id
            )

            if metrics is None:
                # Same meaning as dashboard forwarder:
                # not in MAVProxy master list -> NOT_INCLUDED
                output_links.append(
                    {
                        "name": display_name,
                        "status": "NOT_INCLUDED",
                        "quality_pct": 0.0,
                        "active_tx": False,
                    }
                )
                continue

            enabled = True
            up = bool(
                metrics.get(
                    "up",
                    False,
                )
            )

            if not enabled:
                status = "NOT_INCLUDED"
            elif up:
                status = "UP"
            else:
                status = "DOWN"

            quality = self._quality(
                enabled,
                up,
                metrics,
            )

            output_links.append(
                {
                    "name": display_name,
                    "status": status,
                    "quality_pct": round(
                        float(quality),
                        1,
                    ),
                    "active_tx": (
                        bool(
                            active_tx == link_id
                        )
                        and enabled
                    ),
                }
            )

        # DO NOT add any other top-level or per-link fields.
        # Receiver expects the exact dashboard JSON schema.
        return {
            "links": output_links
        }

    # ------------------------------------------------------------------
    # MAVProxy loop
    # ------------------------------------------------------------------

    def idle_task(self):
        now = time.time()

        if (
            now - self.last_pub
            < self.period
        ):
            return

        self.last_pub = now

        payload = self._build_receiver_payload(
            now
        )

        try:
            raw = json.dumps(
                payload,
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")

            self.sock.sendto(
                raw,
                self.target,
            )

        except Exception:
            self.error_count += 1

            if self.error_count <= 5:
                print(
                    "[ykijson] UDP SEND ERROR:"
                )
                traceback.print_exc()


def init(mpstate):
    return YKIJsonModule(mpstate)
