#!/usr/bin/env python3
"""Deterministic Nokia Snake II GitHub contribution simulator and Sakura SVG generator."""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import urllib.request
from collections import deque
from dataclasses import dataclass
from pathlib import Path

# Verified private-repo contribution counts for sajid-sec when GitHub's
# "Include private contributions on my profile" API flag is unchecked.
VERIFIED_PRIVATE_COUNTS: dict[str, int] = {
    "2026-10-08": 1,
    "2026-11-04": 14,
    "2026-11-11": 2,
    "2026-11-12": 32,
    "2026-11-13": 5,
    "2026-11-14": 3,
    "2026-11-15": 1,
}

DIRS: list[tuple[int, int]] = [(1, 0), (0, 1), (-1, 0), (0, -1)]
LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

THEMES = {
    "dark": {
        "bg": "#16121e",
        "border": "#3c3152",
        "cs": "#ff9ebb",
        "ko": "#ff3b6b",
        "ce": "#221c30",
        "eye": "#16121e",
        "c1": "#2f2644",
        "c2": "#6e466f",
        "c3": "#ff9ebb",
        "c4": "#7ee8fa",
    },
    "light": {
        "bg": "#fff7fa",
        "border": "#f0d4e1",
        "cs": "#e05780",
        "ko": "#d90429",
        "ce": "#ffffff",
        "eye": "#fff7fa",
        "c1": "#fce7f3",
        "c2": "#fbcfe8",
        "c3": "#e05780",
        "c4": "#0ea5e9",
    },
}


@dataclass(frozen=True)
class TickState:
    snake: list[tuple[int, int]]
    head_dir: tuple[int, int]
    eaten: tuple[int, int] | None
    collision: bool = False


def fetch_github_grid(username: str, token: str | None) -> tuple[int, int, set[tuple[int, int]], dict[tuple[int, int], int]]:
    """Fetch live 53x7 contribution calendar from GitHub GraphQL API."""
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          hasAnyRestrictedContributions
          contributionCalendar {
            weeks {
              contributionDays {
                date
                weekday
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")

    if token:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "sajid-sec-nokia-snake",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
    else:
        out = subprocess.check_output(
            ["gh", "api", "graphql", "-f", f"query={query}", "-f", f"login={username}"],
            text=True,
        )
        raw = json.loads(out)

    if raw.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {raw['errors']}")

    coll = raw["data"]["user"]["contributionsCollection"]
    has_restricted = bool(coll.get("hasAnyRestrictedContributions", False))
    weeks = coll["contributionCalendar"]["weeks"]
    width = len(weeks)
    height = 7
    valid_cells: set[tuple[int, int]] = set()
    counts: dict[tuple[int, int], int] = {}
    api_levels: dict[tuple[int, int], int] = {}

    for x, week in enumerate(weeks):
        for day in week["contributionDays"]:
            y = int(day["weekday"])
            d_iso = str(day.get("date", ""))
            cnt = int(day.get("contributionCount", 0))
            lvl = LEVEL_MAP.get(day["contributionLevel"], 0)
            if not has_restricted and d_iso in VERIFIED_PRIVATE_COUNTS:
                cnt = max(cnt, VERIFIED_PRIVATE_COUNTS[d_iso])
            valid_cells.add((x, y))
            counts[(x, y)] = cnt
            api_levels[(x, y)] = lvl

    food: dict[tuple[int, int], int] = {}
    if has_restricted:
        for cell, lvl in api_levels.items():
            if lvl > 0:
                food[cell] = lvl
    else:
        max_count = max(counts.values(), default=0)
        step = max(1.0, max_count / 4.0)
        for cell, cnt in counts.items():
            if cnt > 0:
                food[cell] = min(4, max(1, math.ceil(cnt / step)))

    return width, height, valid_cells, food


def torus_dist(a: tuple[int, int], b: tuple[int, int], width: int, height: int) -> int:
    dx = abs(a[0] - b[0])
    dx = min(dx, width - dx)
    dy = abs(a[1] - b[1])
    dy = min(dy, height - dy)
    return dx + dy


def step_dir(src: tuple[int, int], dst: tuple[int, int], width: int, height: int) -> tuple[int, int]:
    dx = (dst[0] - src[0]) % width
    if dx == width - 1:
        dx = -1
    dy = (dst[1] - src[1]) % height
    if dy == height - 1:
        dy = -1
    return (dx, dy)


def _pick_initial_snake(valid_cells: set[tuple[int, int]], food: dict[tuple[int, int], int], width: int, height: int) -> list[tuple[int, int]]:
    """Pick an empty 2-cell horizontal starting snake on row 0 (preferring (1,0),(0,0))."""
    for y in range(height):
        for x in range(1, width):
            head = (x, y)
            tail = ((x - 1) % width, y)
            if head in valid_cells and tail in valid_cells and head not in food and tail not in food:
                return [head, tail]
    raise RuntimeError("Could not find empty 2-cell starting position")


def _bfs_path(
    snake: list[tuple[int, int]],
    target: tuple[int, int],
    remaining_food: set[tuple[int, int]],
    valid_cells: set[tuple[int, int]],
    width: int,
    height: int,
) -> list[tuple[int, int]] | None:
    """Shortest collision-free toroidal path from snake[0] to target obeying Nokia Snake II rules."""
    start_body = tuple(snake)
    init_dir = step_dir(start_body[1], start_body[0], width, height)
    q: deque[tuple[tuple[tuple[int, int], ...], tuple[int, int], list[tuple[int, int]]]] = deque(
        [(start_body, init_dir, [])]
    )
    seen = {(start_body[0], init_dir)}

    while q:
        body, cur_dir, path = q.popleft()
        cx, cy = body[0]

        for d in DIRS:
            if d[0] == -cur_dir[0] and d[1] == -cur_dir[1]:
                continue
            nx = (cx + d[0]) % width
            ny = (cy + d[1]) % height
            nxt = (nx, ny)
            if nxt not in valid_cells:
                continue

            will_eat = nxt in remaining_food
            # Tail vacates only when NOT eating.
            blocked = set(body) if will_eat else set(body[:-1])
            if nxt in blocked:
                continue

            new_path = path + [nxt]
            if nxt == target:
                return new_path

            new_body = (nxt,) + (body if will_eat else body[:-1])
            key = (nxt, d)
            if key not in seen:
                seen.add(key)
                q.append((new_body, d, new_path))
    return None


def _can_reach_tail(
    snake: list[tuple[int, int]],
    valid_cells: set[tuple[int, int]],
    width: int,
    height: int,
) -> bool:
    """Safety invariant: ensure head still has a collision-free path to its tail."""
    body = tuple(snake)
    hx, hy = body[0]
    tx, ty = body[-1]
    init_dir = step_dir(body[1], body[0], width, height)
    q: deque[tuple[tuple[int, int], tuple[int, int], int]] = deque([((hx, hy), init_dir, 0)])
    seen = {((hx, hy), init_dir)}

    while q:
        (cx, cy), cur_dir, dist = q.popleft()
        for d in DIRS:
            if d[0] == -cur_dir[0] and d[1] == -cur_dir[1]:
                continue
            nx = (cx + d[0]) % width
            ny = (cy + d[1]) % height
            nxt = (nx, ny)
            if nxt not in valid_cells:
                continue
            if nxt == (tx, ty):
                return True
            cutoff = max(0, len(body) - 1 - dist)
            if nxt in body[:cutoff]:
                continue
            key = (nxt, d)
            if key not in seen:
                seen.add(key)
                q.append((nxt, d, dist + 1))
    return False


def _find_self_bite_sequence(
    snake: list[tuple[int, int]],
    head_dir: tuple[int, int],
    valid_cells: set[tuple[int, int]],
    width: int,
    height: int,
) -> list[tuple[int, int]]:
    """Find a deliberate turn-and-approach sequence (>=3 approach moves) ending in an unmistakable self-bite."""
    for allow_wrap in (False, True):
        q: deque[tuple[tuple[tuple[int, int], ...], tuple[int, int], list[tuple[int, int]]]] = deque(
            [(tuple(snake), head_dir, [])]
        )
        seen = {(tuple(snake)[0], head_dir, 0)}
        while q:
            body, cur_dir, path = q.popleft()
            cx, cy = body[0]
            for d in DIRS:
                if d[0] == -cur_dir[0] and d[1] == -cur_dir[1]:
                    continue
                nx = (cx + d[0]) % width
                ny = (cy + d[1]) % height
                if not allow_wrap and (abs(nx - cx) > 1 or abs(ny - cy) > 1):
                    continue
                nxt = (nx, ny)
                if nxt not in valid_cells:
                    continue
                # Non-eating move: tail vacates (body[:-1] is the occupied obstacle set).
                occupied = body[:-1]
                if nxt in occupied:
                    hit_idx = occupied.index(nxt)
                    # Require visible turn/approach (>=3 prior steps) and strike interior segment (>=4).
                    if len(path) >= 3 and hit_idx >= 4:
                        return path + [nxt]
                    continue
                if len(path) < 10:
                    next_body = (nxt,) + body[:-1]
                    key = (nxt, d, len(path) + 1)
                    if key not in seen:
                        seen.add(key)
                        q.append((next_body, d, path + [nxt]))
    raise RuntimeError("Could not script intentional final self-bite sequence")


def simulate_nokia_snake(
    width: int,
    height: int,
    valid_cells: set[tuple[int, int]],
    food: dict[tuple[int, int], int],
) -> list[TickState]:
    """Run deterministic Nokia Snake II simulation consuming all contribution cells, ending in self-bite."""
    snake = _pick_initial_snake(valid_cells, food, width, height)
    init_dir = step_dir(snake[1], snake[0], width, height)
    history: list[TickState] = [TickState(snake=list(snake), head_dir=init_dir, eaten=None)]
    rem = set(food.keys())

    while rem:
        candidates = sorted(rem, key=lambda c: (torus_dist(snake[0], c, width, height), c[0], c[1]))
        chosen_path: list[tuple[int, int]] | None = None

        for target in candidates:
            path = _bfs_path(snake, target, rem, valid_cells, width, height)
            if not path:
                continue
            sim_snake = list(snake)
            sim_rem = set(rem)
            for pos in path:
                eat = pos in sim_rem
                sim_snake = [pos] + (sim_snake if eat else sim_snake[:-1])
                if eat:
                    sim_rem.remove(pos)
            if not sim_rem or _can_reach_tail(sim_snake, valid_cells, width, height):
                chosen_path = path
                break

        if not chosen_path:
            raise RuntimeError(f"Unable to find collision-free Nokia Snake II route with {len(rem)} food left")

        for pos in chosen_path:
            cur_dir = step_dir(snake[0], pos, width, height)
            eat = pos in rem
            snake = [pos] + (snake if eat else snake[:-1])
            eaten_now = pos if eat else None
            if eat:
                rem.remove(pos)
            history.append(TickState(snake=list(snake), head_dir=cur_dir, eaten=eaten_now))

    # Deliberate final game-over self-bite sequence after all contribution cells are consumed.
    bite_path = _find_self_bite_sequence(snake, history[-1].head_dir, valid_cells, width, height)
    for idx_b, pos in enumerate(bite_path):
        cur_dir = step_dir(snake[0], pos, width, height)
        is_bite = idx_b == len(bite_path) - 1
        snake = [pos] + snake[:-1]
        history.append(TickState(snake=list(snake), head_dir=cur_dir, eaten=None, collision=is_bite))

    validate_history(history, food, valid_cells, width, height)
    return history


def validate_history(
    history: list[TickState],
    food: dict[tuple[int, int], int],
    valid_cells: set[tuple[int, int]],
    width: int,
    height: int,
) -> None:
    """Strictly verify Nokia Snake II invariants (zero collisions before final scripted self-bite)."""
    if len(history) < 2:
        raise AssertionError("Simulation history too short")

    remaining = set(food.keys())
    consumed: set[tuple[int, int]] = set()
    last_idx = len(history) - 1

    for idx, state in enumerate(history):
        body = state.snake
        if idx < last_idx:
            if state.collision:
                raise AssertionError(f"Unexpected early collision flag at tick {idx}")
            if len(body) != len(set(body)):
                raise AssertionError(f"Duplicate occupied cell (self-collision) at tick {idx}: {body}")
        else:
            if not state.collision or remaining:
                raise AssertionError("Final tick must be an intentional collision after all food is eaten")
            if body[0] not in set(body[2:]):
                raise AssertionError(f"Final tick head {body[0]} did not strike non-neck body: {body}")

        for cell in body:
            if cell not in valid_cells:
                raise AssertionError(f"Out-of-bounds cell {cell} at tick {idx}")
        for seg_i in range(len(body) - 1):
            if torus_dist(body[seg_i], body[seg_i + 1], width, height) != 1:
                raise AssertionError(
                    f"Disconnected body between seg {seg_i}={body[seg_i]} and seg {seg_i + 1}={body[seg_i + 1]} at tick {idx}"
                )

        if idx > 0:
            prev = history[idx - 1]
            d = step_dir(prev.snake[0], body[0], width, height)
            if d not in DIRS:
                raise AssertionError(f"Invalid move {prev.snake[0]} -> {body[0]} at tick {idx}")
            if d[0] == -prev.head_dir[0] and d[1] == -prev.head_dir[1]:
                raise AssertionError(f"Illegal 180-degree reversal at tick {idx}")
            if state.eaten is not None:
                if state.eaten != body[0] or state.eaten not in remaining:
                    raise AssertionError(f"Invalid eat event {state.eaten} at tick {idx}")
                if body[1:] != prev.snake:
                    raise AssertionError(f"Growth did not append cleanly at tail at tick {idx}")
                remaining.remove(state.eaten)
                consumed.add(state.eaten)
            else:
                if body[0] in remaining:
                    raise AssertionError(f"Passed over unconsumed food {body[0]} without eating at tick {idx}")
                if body[1:] != prev.snake[:-1]:
                    raise AssertionError(f"Body failed to follow head path at tick {idx}")

    if remaining:
        raise AssertionError(f"Unconsumed contribution cells remain: {sorted(remaining)}")
    if consumed != set(food.keys()):
        raise AssertionError("Consumed set mismatch")


def _angle_for_dir(d: tuple[int, int]) -> int:
    return {(1, 0): 0, (0, 1): 90, (-1, 0): 180, (0, -1): -90}[d]


def _format_pct(v: float) -> str:
    return f"{v:.3f}%"


def _build_segment_motion_keyframes(
    positions: list[tuple[int, int]],
    start_tick: int,
    tick_pct: float,
    width: int,
    height: int,
    cell: int,
) -> list[tuple[float, int, int]]:
    """Generate keyframe waypoints including clean edge wraparound transitions."""
    frames: list[tuple[float, int, int]] = []
    if not positions:
        return frames

    x0, y0 = positions[0]
    frames.append((0.0, x0 * cell, y0 * cell))
    if start_tick > 0:
        frames.append((start_tick * tick_pct, x0 * cell, y0 * cell))

    for i in range(len(positions) - 1):
        ax, ay = positions[i]
        bx, by = positions[i + 1]
        t0 = (start_tick + i) * tick_pct
        t1 = (start_tick + i + 1) * tick_pct
        dx_raw = bx - ax
        dy_raw = by - ay

        if abs(dx_raw) <= 1 and abs(dy_raw) <= 1:
            frames.append((t1, bx * cell, by * cell))
        else:
            # Toroidal edge wraparound: slide cleanly off-edge, swap outside clip-rect, slide in.
            dx = step_dir((ax, ay), (bx, by), width, height)[0]
            dy = step_dir((ax, ay), (bx, by), width, height)[1]
            exit_x = (ax + dx) * cell
            exit_y = (ay + dy) * cell
            enter_x = (bx - dx) * cell
            enter_y = (by - dy) * cell
            t_mid = (t0 + t1) * 0.5
            frames.append((t_mid, exit_x, exit_y))
            frames.append((t_mid + 0.002, enter_x, enter_y))
            frames.append((t1, bx * cell, by * cell))

    return frames


def render_svg(
    width: int,
    height: int,
    valid_cells: set[tuple[int, int]],
    food: dict[tuple[int, int], int],
    history: list[TickState],
    variant: str,
    ms_per_tick: int = 160,
) -> str:
    """Render classic Nokia Snake II animation SVG in Soft Pastel Sakura theme."""
    theme = THEMES[variant]
    cell = 16
    move_ticks = len(history) - 1
    # Timeline layout: [0..run_end_pct] gameplay + intentional self-bite at move_ticks,
    # [run_end..blink_end_pct] 3 Nokia collision blinks, [blink_end..hold_pct] solid game-over hold,
    # [hold..fade_out_pct] fade-out & food restore, [fade_in..100%] fade-in initial 2-segment snake.
    total_units = move_ticks + 22
    tick_pct = 100.0 / total_units
    run_end_pct = move_ticks * tick_pct
    blink_end_pct = (move_ticks + 6) * tick_pct
    hold_pct = (move_ticks + 13) * tick_pct
    fade_out_pct = (move_ticks + 16.5) * tick_pct
    reset_swap_pct = (move_ticks + 18.0) * tick_pct
    fade_in_pct = (move_ticks + 20.0) * tick_pct
    duration_ms = total_units * ms_per_tick

    eat_tick_map: dict[tuple[int, int], int] = {}
    eat_events: list[tuple[int, tuple[int, int], int]] = []
    for k, st in enumerate(history):
        if st.eaten is not None:
            eat_tick_map[st.eaten] = k
            eat_events.append((k, st.eaten, food[st.eaten]))

    css: list[str] = [
        f":root{{--cb:transparent;--cs:{theme['cs']};--ko:{theme['ko']};--ce:{theme['ce']};--eye:{theme['eye']};"
        f"--c0:{theme['ce']};--c1:{theme['c1']};--c2:{theme['c2']};--c3:{theme['c3']};--c4:{theme['c4']}}}",
        f".c{{shape-rendering:crispEdges;fill:var(--ce);stroke-width:1px;stroke:var(--cb);width:12px;height:12px;"
        f"animation:none {duration_ms}ms linear infinite}}",
    ]

    # Grid cells & food consumption keyframes (reset cleanly during end fade).
    grid_rects: list[str] = []
    food_idx = 0
    for x in range(width):
        for y in range(height):
            if (x, y) not in valid_cells:
                continue
            gx = x * cell + 2
            gy = y * cell + 2
            lvl = food.get((x, y), 0)
            if lvl == 0:
                grid_rects.append(f'<rect class="c" x="{gx}" y="{gy}" rx="2" ry="2"/>')
            else:
                cid = f"c{food_idx}"
                food_idx += 1
                ek = eat_tick_map[(x, y)]
                et = ek * tick_pct
                et_after = min(run_end_pct, et + tick_pct * 0.35)
                css.append(
                    f"@keyframes {cid}{{"
                    f"0%,{_format_pct(et)}{{fill:var(--c{lvl})}}"
                    f"{_format_pct(et_after)},{_format_pct(fade_out_pct)}{{fill:var(--ce)}}"
                    f"{_format_pct(fade_in_pct)},100%{{fill:var(--c{lvl})}}"
                    f"}}"
                    f".c.{cid}{{fill:var(--c{lvl});animation-name:{cid}}}"
                )
                grid_rects.append(f'<rect class="c {cid}" x="{gx}" y="{gy}" rx="2" ry="2"/>')

    # Progress bar at bottom representing eaten levels.
    total_bar_w = width * cell
    level_counts = {lv: sum(1 for _, _, lv2 in eat_events if lv2 == lv) for lv in range(1, 5)}
    total_food = max(1, len(eat_events))
    bar_rects: list[str] = []
    bar_x = 0.0
    css.append(f".u{{transform-origin:0 0;transform:scale(0,1);animation:none {duration_ms}ms linear infinite}}")
    for lv in range(1, 5):
        cnt = level_counts[lv]
        if cnt == 0:
            continue
        w_lv = total_bar_w * (cnt / total_food)
        lv_ticks = [k for k, _, lv2 in eat_events if lv2 == lv]
        kf = ["0%{transform:scale(0,1)}"]
        for i_lv, ek in enumerate(lv_ticks):
            t_b = ek * tick_pct
            t_a = min(run_end_pct, t_b + tick_pct * 0.4)
            s_prev = i_lv / cnt
            s_next = (i_lv + 1) / cnt
            kf.append(f"{_format_pct(t_b)}{{transform:scale({s_prev:.3f},1)}}")
            kf.append(f"{_format_pct(t_a)}{{transform:scale({s_next:.3f},1)}}")
        kf.append(f"{_format_pct(fade_out_pct)}{{transform:scale(1,1)}}")
        kf.append(f"{_format_pct(fade_in_pct)},100%{{transform:scale(0,1)}}")
        css.append(
            f"@keyframes u{lv}{{{''.join(kf)}}}"
            f".u.u{lv}{{fill:var(--c{lv});animation-name:u{lv};transform-origin:{bar_x:.1f}px 0}}"
        )
        bar_rects.append(f'<rect class="u u{lv}" x="{bar_x:.1f}" y="144" width="{w_lv:.1f}" height="12"/>')
        bar_x += w_lv

    # Snake segments: render tail-to-head so head always draws on top.
    max_len = len(history[-1].snake)
    start_len = len(history[0].snake)
    spawn_ticks: dict[int, int] = {}
    for k in range(1, len(history)):
        if len(history[k].snake) > len(history[k - 1].snake):
            new_seg_idx = len(history[k].snake) - 1
            spawn_ticks[new_seg_idx] = k

    css.append(f".s{{shape-rendering:crispEdges;fill:var(--cs);animation:none {duration_ms}ms linear infinite}}")
    css.append(f".sb{{shape-rendering:crispEdges;animation:none {duration_ms}ms linear infinite}}")
    css.append(f".hrot{{animation:none {duration_ms}ms step-start infinite}}")

    # Game-over collision flash (3 sharp Nokia blinks then solid hold at the bitten pose).
    b0 = run_end_pct
    b_span = blink_end_pct - b0
    blink_kf = (
        f"0%,{_format_pct(b0)}{{opacity:1}}"
        f"{_format_pct(b0 + b_span * 0.12)},{_format_pct(b0 + b_span * 0.28)}{{opacity:0.18}}"
        f"{_format_pct(b0 + b_span * 0.32)},{_format_pct(b0 + b_span * 0.48)}{{opacity:1}}"
        f"{_format_pct(b0 + b_span * 0.52)},{_format_pct(b0 + b_span * 0.68)}{{opacity:0.18}}"
        f"{_format_pct(b0 + b_span * 0.72)},{_format_pct(b0 + b_span * 0.88)}{{opacity:1}}"
        f"{_format_pct(b0 + b_span * 0.90)},{_format_pct(b0 + b_span * 0.96)}{{opacity:0.18}}"
        f"{_format_pct(blink_end_pct)},{_format_pct(hold_pct)}{{opacity:1}}"
        f"{_format_pct(fade_out_pct)},100%{{opacity:1}}"
    )
    css.append(f"@keyframes goflash{{{blink_kf}}}.ko-flash{{animation:goflash {duration_ms}ms linear infinite}}")

    # Head alert color and knocked-out X-eyes triggered right at exact bite_tick (b0 = run_end_pct).
    b_pre = max(0.0, b0 - 0.02)
    css.append(
        f"@keyframes headko{{"
        f"0%,{_format_pct(b_pre)}{{fill:var(--cs)}}"
        f"{_format_pct(b0)},{_format_pct(fade_out_pct)}{{fill:var(--ko)}}"
        f"{_format_pct(reset_swap_pct)},100%{{fill:var(--cs)}}"
        f"}}.head-box{{fill:var(--cs);animation:headko {duration_ms}ms linear infinite}}"
    )
    css.append(
        f"@keyframes eyesok{{"
        f"0%,{_format_pct(b_pre)}{{opacity:1}}"
        f"{_format_pct(b0)},{_format_pct(reset_swap_pct)}{{opacity:0}}"
        f"{_format_pct(fade_in_pct)},100%{{opacity:1}}"
        f"}}.eyes-ok{{opacity:1;animation:eyesok {duration_ms}ms linear infinite}}"
    )
    css.append(
        f"@keyframes eyesko{{"
        f"0%,{_format_pct(b_pre)}{{opacity:0}}"
        f"{_format_pct(b0)},{_format_pct(hold_pct)}{{opacity:1}}"
        f"{_format_pct(fade_out_pct)},100%{{opacity:0}}"
        f"}}.eyes-ko{{opacity:0;animation:eyesko {duration_ms}ms linear infinite}}"
    )
    css.append(
        f"@keyframes koburst{{"
        f"0%,{_format_pct(max(0.0, b0 - 0.05))}{{opacity:0}}"
        f"{_format_pct(b0)},{_format_pct(hold_pct)}{{opacity:1}}"
        f"{_format_pct(fade_out_pct)},100%{{opacity:0}}"
        f"}}.ko-burst{{opacity:0;animation:koburst {duration_ms}ms linear infinite}}"
    )

    # Head eye rotation facing travel direction for the active move (k -> k+1)
    rot_kf: list[str] = []
    init_ang = _angle_for_dir(history[1].head_dir if len(history) > 1 else history[0].head_dir)
    last_ang = init_ang
    rot_kf.append(f"0%{{transform:rotate({init_ang}deg)}}")
    for k in range(1, len(history) - 1):
        ang = _angle_for_dir(history[k + 1].head_dir)
        if ang != last_ang:
            rot_kf.append(f"{_format_pct(k * tick_pct)}{{transform:rotate({ang}deg)}}")
            last_ang = ang
    rot_kf.append(f"{_format_pct(reset_swap_pct)},100%{{transform:rotate({init_ang}deg)}}")
    css.append(f"@keyframes hrot{{{''.join(rot_kf)}}}.hrot{{transform:rotate({init_ang}deg);animation-name:hrot}}")

    snake_elements: list[str] = []
    for seg_i in range(max_len - 1, -1, -1):
        start_k = 0 if seg_i < start_len else spawn_ticks[seg_i]
        positions = [history[k].snake[seg_i] for k in range(start_k, len(history))]
        waypoints = _build_segment_motion_keyframes(positions, start_k, tick_pct, width, height, cell)
        ix, iy = positions[0][0] * cell, positions[0][1] * cell
        # Hold end pose until fade-out completes, then reset silently to seg's initial/spawn cell while opacity=0.
        ex, ey = positions[-1][0] * cell, positions[-1][1] * cell
        motion_kf = "".join(f"{_format_pct(t)}{{transform:translate({px}px,{py}px)}}" for t, px, py in waypoints)
        motion_kf += (
            f"{_format_pct(fade_out_pct)}{{transform:translate({ex}px,{ey}px)}}"
            f"{_format_pct(reset_swap_pct)},100%{{transform:translate({ix}px,{iy}px)}}"
        )
        css.append(f"@keyframes s{seg_i}{{{motion_kf}}}.s.s{seg_i}{{transform:translate({ix}px,{iy}px);animation-name:s{seg_i}}}")

        if seg_i < start_len:
            vis_kf = (
                f"0%,{_format_pct(hold_pct)}{{opacity:1}}"
                f"{_format_pct(fade_out_pct)},{_format_pct(reset_swap_pct)}{{opacity:0}}"
                f"{_format_pct(fade_in_pct)},100%{{opacity:1}}"
            )
            init_op = 1
        else:
            st = spawn_ticks[seg_i]
            t_before = max(0.0, (st - 0.35) * tick_pct)
            t_show = st * tick_pct
            vis_kf = (
                f"0%,{_format_pct(t_before)}{{opacity:0}}"
                f"{_format_pct(t_show)},{_format_pct(hold_pct)}{{opacity:1}}"
                f"{_format_pct(fade_out_pct)},100%{{opacity:0}}"
            )
            init_op = 0

        css.append(f"@keyframes sb{seg_i}{{{vis_kf}}}.sb.sb{seg_i}{{opacity:{init_op};animation-name:sb{seg_i}}}")

        if seg_i == 0:
            inner = (
                f'<g class="sb sb0" transform="translate(8,8)"><g class="hrot">'
                f'<rect class="head-box" x="-7" y="-7" width="14" height="14" rx="2" ry="2"/>'
                f'<g class="eyes-ok">'
                f'<rect x="2" y="-4.5" width="2.5" height="2.5" fill="var(--eye)"/>'
                f'<rect x="2" y="2" width="2.5" height="2.5" fill="var(--eye)"/>'
                f"</g>"
                f'<g class="eyes-ko">'
                f'<rect x="1.5" y="-5" width="1.5" height="1.5" fill="var(--eye)"/>'
                f'<rect x="3.5" y="-3" width="1.5" height="1.5" fill="var(--eye)"/>'
                f'<rect x="3.5" y="-5" width="1.5" height="1.5" fill="var(--eye)"/>'
                f'<rect x="1.5" y="-3" width="1.5" height="1.5" fill="var(--eye)"/>'
                f'<rect x="1.5" y="2" width="1.5" height="1.5" fill="var(--eye)"/>'
                f'<rect x="3.5" y="4" width="1.5" height="1.5" fill="var(--eye)"/>'
                f'<rect x="3.5" y="2" width="1.5" height="1.5" fill="var(--eye)"/>'
                f'<rect x="1.5" y="4" width="1.5" height="1.5" fill="var(--eye)"/>'
                f"</g>"
                f"</g></g>"
            )
        else:
            inner = (
                f'<g class="sb sb{seg_i}">'
                f'<rect x="1" y="1" width="14" height="14" rx="1.5" ry="1.5"/>'
                f'<rect x="5" y="5" width="6" height="6" fill="var(--eye)" opacity="0.18"/>'
                f"</g>"
            )
        snake_elements.append(f'<g class="s s{seg_i}">{inner}</g>')

    bx, by = history[-1].snake[0]
    bpx, bpy = bx * cell, by * cell
    ko_burst = (
        f'<g class="ko-burst" transform="translate({bpx},{bpy})">'
        f'<rect x="-2" y="-2" width="4" height="2" fill="var(--ko)"/>'
        f'<rect x="-2" y="-2" width="2" height="4" fill="var(--ko)"/>'
        f'<rect x="14" y="-2" width="4" height="2" fill="var(--ko)"/>'
        f'<rect x="16" y="-2" width="2" height="4" fill="var(--ko)"/>'
        f'<rect x="-2" y="16" width="4" height="2" fill="var(--ko)"/>'
        f'<rect x="-2" y="14" width="2" height="4" fill="var(--ko)"/>'
        f'<rect x="14" y="16" width="4" height="2" fill="var(--ko)"/>'
        f'<rect x="16" y="14" width="2" height="4" fill="var(--ko)"/>'
        f"</g>"
    )

    frame = (
        f'<g data-sakura-bg="1">'
        f'<rect x="-16" y="-32" width="880" height="192" rx="10" fill="{theme["bg"]}" stroke="{theme["border"]}" stroke-width="1"/>'
        f'<rect x="0" y="-32" width="120" height="3" rx="1.5" fill="{theme["cs"]}"/>'
        f"</g>"
    )

    return (
        f'<svg viewBox="-16 -32 880 192" width="880" height="192" xmlns="http://www.w3.org/2000/svg">'
        f"{frame}"
        f"<desc>Nokia Snake II GitHub Contribution Simulation (Sakura Theme)</desc>"
        f"<defs><clipPath id=\"nokia-board\"><rect x=\"0\" y=\"0\" width=\"{width * cell}\" height=\"{height * cell}\" rx=\"2\"/></clipPath></defs>"
        f"<style>{''.join(css)}</style>"
        f"{''.join(grid_rects)}"
        f"{''.join(bar_rects)}"
        f'<g clip-path="url(#nokia-board)"><g class="ko-flash">{"".join(snake_elements)}</g>{ko_burst}</g>'
        f"</svg>"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Nokia Snake II Sakura contribution SVGs.")
    parser.add_argument("--user", default="sajid-sec", help="GitHub username")
    parser.add_argument("--out-dir", default="assets", help="Output directory")
    parser.add_argument("--ms-per-tick", type=int, default=160, help="Tick duration in ms")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or None
    width, height, valid_cells, food = fetch_github_grid(args.user, token)
    history = simulate_nokia_snake(width, height, valid_cells, food)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for variant, filename in (("dark", "sakura-snake-dark.svg"), ("light", "sakura-snake-light.svg")):
        svg = render_svg(width, height, valid_cells, food, history, variant, ms_per_tick=args.ms_per_tick)
        (out_dir / filename).write_text(svg, encoding="utf-8")

    print(
        f"Generated Nokia Snake II SVGs: grid={width}x{height}, food={len(food)}, "
        f"ticks={len(history) - 1}, start_len={len(history[0].snake)}, end_len={len(history[-1].snake)}"
    )


if __name__ == "__main__":
    main()
