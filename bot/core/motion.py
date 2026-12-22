"""Smooth player orientation helpers."""

import math
import time

import minescript as m
import bot.core.constants as C
from . import player


def _wrap_yaw(angle):
    wrapped = (float(angle) + 180.0) % 360.0 - 180.0
    if wrapped <= -180.0:
        wrapped += 360.0
    return wrapped


def _clamp_pitch(pitch):
    return max(-90.0, min(90.0, float(pitch)))


def _look_angles(tx, ty, tz):
    ox = player.x
    oy = player.y + C.PLAYER_EYE_HEIGHT
    oz = player.z

    dx = tx - ox
    dy = ty - oy
    dz = tz - oz

    yaw = _wrap_yaw(math.degrees(math.atan2(dz, dx)) - 90.0)
    pitch = _clamp_pitch(-math.degrees(math.atan2(dy, math.hypot(dx, dz))))
    return yaw, pitch


def set_orientation(yaw, pitch, update_hz=60.0):
    """Smoothly turn the player toward the target yaw and pitch."""
    start_yaw = _wrap_yaw(player.yaw)
    start_pitch = _clamp_pitch(player.pitch)
    target_yaw = _wrap_yaw(yaw)
    target_pitch = _clamp_pitch(pitch)

    yaw_error = _wrap_yaw(target_yaw - start_yaw)
    pitch_error = target_pitch - start_pitch
    
    if (abs(yaw_error)   <= C.MOTION_DEADBAND_DEG and
        abs(pitch_error) <= C.MOTION_DEADBAND_DEG):
        return
    
    yaw_deg_per_sec = max(C.MOTION_YAW_MAX_DEG_PER_TICK, 1e-6) * 20.0
    pitch_deg_per_sec = max(C.MOTION_PITCH_MAX_DEG_PER_TICK, 1e-6) * 20.0

    yaw_sec = (abs(yaw_error) / yaw_deg_per_sec) * 1.85
    pitch_sec = (abs(pitch_error) / pitch_deg_per_sec) * 1.85
    kp_scale = max(0.25, min(2.0, 0.35 / max(C.MOTION_KP, 1e-6)))
    
    duration = max(0.05, max(yaw_sec, pitch_sec) * kp_scale)
    min_interval = 1.0 / update_hz if update_hz else 0.0

    start_time = time.perf_counter()
    last_update = 0.0

    with m.render_loop:
        while True:
            now = time.perf_counter()
            elapsed = now - start_time
            t = min(1.0, elapsed / duration)

            # Update only when enough time has passed (or on the final frame)
            if (now - last_update) >= min_interval or t >= 1.0:
                ease = t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
                current_yaw = _wrap_yaw(start_yaw + yaw_error * ease)
                current_pitch = _clamp_pitch(start_pitch + pitch_error * ease)
                m.player_set_orientation(current_yaw, current_pitch)
                last_update = now

            if t >= 1.0:
                break


def aim_at(tx, ty, tz):
    """Smoothly aim the player at the world position (tx, ty, tz)."""
    yaw, pitch = _look_angles(tx, ty, tz)
    set_orientation(yaw, pitch)
