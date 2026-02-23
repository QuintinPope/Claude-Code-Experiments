#!/usr/bin/env python3
"""
A colorful terminal animation to display inside Claude Code.
Renders a spinning 3D cube with ANSI color codes.
"""

import time
import math
import sys
import os


# ANSI color codes
RESET = "\033[0m"
BOLD = "\033[1m"
CLEAR_LINE = "\033[2K"
CURSOR_UP = "\033[A"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"

COLORS = [
    "\033[38;5;196m",  # red
    "\033[38;5;208m",  # orange
    "\033[38;5;226m",  # yellow
    "\033[38;5;46m",   # green
    "\033[38;5;51m",   # cyan
    "\033[38;5;21m",   # blue
    "\033[38;5;129m",  # violet
    "\033[38;5;201m",  # magenta
]


def rotate_x(x, y, z, angle):
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    return x, y * cos_a - z * sin_a, y * sin_a + z * cos_a


def rotate_y(x, y, z, angle):
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    return x * cos_a + z * sin_a, y, -x * sin_a + z * cos_a


def rotate_z(x, y, z, angle):
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    return x * cos_a - y * sin_a, x * sin_a + y * cos_a, z


def project(x, y, z, width, height, fov=5, viewer_distance=5):
    factor = fov / (viewer_distance + z)
    px = x * factor * (width // 4) + width // 2
    py = -y * factor * (width // 4) + height // 2
    return int(px), int(py)


def render_cube(angle_x, angle_y, angle_z, width=80, height=24):
    # 8 vertices of the unit cube
    vertices = [
        (-1, -1, -1), ( 1, -1, -1), ( 1,  1, -1), (-1,  1, -1),
        (-1, -1,  1), ( 1, -1,  1), ( 1,  1,  1), (-1,  1,  1),
    ]

    # 12 edges (pairs of vertex indices)
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),  # back face
        (4, 5), (5, 6), (6, 7), (7, 4),  # front face
        (0, 4), (1, 5), (2, 6), (3, 7),  # connecting edges
    ]

    # Rotate vertices
    rotated = []
    for vx, vy, vz in vertices:
        vx, vy, vz = rotate_x(vx, vy, vz, angle_x)
        vx, vy, vz = rotate_y(vx, vy, vz, angle_y)
        vx, vy, vz = rotate_z(vx, vy, vz, angle_z)
        rotated.append((vx, vy, vz))

    # Create canvas
    canvas = [[' '] * width for _ in range(height)]
    color_canvas = [[''] * width for _ in range(height)]

    # Draw edges using Bresenham's line algorithm
    for edge_idx, (i, j) in enumerate(edges):
        x0, y0 = project(*rotated[i], width, height)
        x1, y1 = project(*rotated[j], width, height)
        color = COLORS[edge_idx % len(COLORS)]

        # Bresenham's line
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy

        cx, cy = x0, y0
        steps = 0
        while steps < 200:
            if 0 <= cx < width and 0 <= cy < height:
                canvas[cy][cx] = '█'
                color_canvas[cy][cx] = color
            if cx == x1 and cy == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                cx += sx
            if e2 < dx:
                err += dx
                cy += sy
            steps += 1

    # Draw vertices
    for vi, (vx, vy, vz) in enumerate(rotated):
        px, py = project(vx, vy, vz, width, height)
        if 0 <= px < width and 0 <= py < height:
            canvas[py][px] = '◉'
            color_canvas[py][px] = COLORS[vi % len(COLORS)] + BOLD

    return canvas, color_canvas


def render_frame(canvas, color_canvas, frame, total_frames):
    lines = []
    progress = frame / total_frames
    bar_width = 40
    filled = int(bar_width * progress)
    bar = '█' * filled + '░' * (bar_width - filled)
    color_idx = int(progress * (len(COLORS) - 1))
    bar_color = COLORS[color_idx]

    header = f"{BOLD}\033[38;5;255m  ╔══════════════════════════════════════════════════════╗\033[0m"
    title  = f"{BOLD}\033[38;5;255m  ║        {COLORS[frame % len(COLORS)]}✦  Claude Code  —  3D Cube Animation  ✦\033[38;5;255m        ║\033[0m"
    footer = f"{BOLD}\033[38;5;255m  ╚══════════════════════════════════════════════════════╝\033[0m"

    lines.append(header)
    lines.append(title)
    lines.append(footer)
    lines.append("")

    for row_idx, (row, color_row) in enumerate(zip(canvas, color_canvas)):
        line = ""
        for ch, col in zip(row, color_row):
            if col:
                line += col + ch + RESET
            else:
                line += ch
        lines.append(line)

    lines.append("")
    lines.append(f"  {bar_color}[{bar}] {int(progress * 100):3d}%{RESET}")
    lines.append("")
    lines.append(f"  {BOLD}\033[38;5;245mFrame {frame + 1}/{total_frames}   Angle: {math.degrees(frame * 0.07):.1f}°{RESET}")

    return lines


def animate(total_frames=120, fps=20):
    frame_delay = 1.0 / fps

    sys.stdout.write(HIDE_CURSOR)
    sys.stdout.flush()

    try:
        width = min(os.get_terminal_size().columns, 80)
    except OSError:
        width = 80
    height = 22

    try:
        # First frame: print all lines fresh
        angle = 0.0
        canvas, color_canvas = render_cube(angle, angle * 1.3, angle * 0.7, width, height)
        lines = render_frame(canvas, color_canvas, 0, total_frames)
        num_lines = len(lines)

        print('\n'.join(lines))
        sys.stdout.flush()

        for frame in range(1, total_frames):
            start = time.time()
            angle = frame * 0.07

            canvas, color_canvas = render_cube(angle, angle * 1.3, angle * 0.7, width, height)
            new_lines = render_frame(canvas, color_canvas, frame, total_frames)

            # Move cursor up to overwrite previous frame
            sys.stdout.write(f"\033[{num_lines}A")

            for line in new_lines:
                sys.stdout.write(CLEAR_LINE + line + "\n")

            sys.stdout.flush()

            elapsed = time.time() - start
            sleep_time = frame_delay - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)

        print(f"\n  {BOLD}\033[38;5;46m✓ Animation complete!{RESET}\n")

    except KeyboardInterrupt:
        print(f"\n\n  {BOLD}\033[38;5;226mAnimation interrupted.{RESET}\n")
    finally:
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()


if __name__ == "__main__":
    animate()
