# Game Rules & Mechanics

## Canvas

| Property | Value |
|---|---|
| Width | 800 px |
| Height | 600 px |
| Coordinate origin | Top-left |

---

## Ball

| Property | Value |
|---|---|
| Radius | 8 px |
| Initial speed | 300 px/s |
| Max speed (cap) | 700 px/s |
| Speed increase per hit | ×1.05 (5%), capped at max |
| Serve angle variance | ±22.5° from horizontal |
| Wall bounce | Top/bottom walls reflect `vy`. No ceiling/floor scoring. |

---

## Paddles

| Property | P1 (left) | P2 (right) |
|---|---|---|
| Starting X | 20 px | 768 px |
| Width | 12 px | 12 px |
| Height | 80 px | 80 px |
| Speed | 400 px/s | 400 px/s |
| Keys | `W` (up) / `S` (down) | `↑` (up) / `↓` (down) |
| Clamping | Cannot leave the canvas vertically | Same |

### Bounce angle
- Hit position is normalized: top edge = −1, center = 0, bottom edge = +1.
- Max deflection angle: **45°** from horizontal.
- Center hit → ball returns nearly straight; edge hit → sharp angle.

---

## Scoring

| Rule | Value |
|---|---|
| Point for P1 | Ball exits past P2's side (x > canvas width) |
| Point for P2 | Ball exits past P1's side (x < 0) |
| Win condition | First to **11** points |
| Win margin | **Win by 1**. No 2-point lead is required. |
| Tiebreak / deuce | **None**. At `10-10`, the next point wins `11-10`. |
| Initial Serve Delay | 3.0 s countdown (`starting` state) |
| Serve delay after point | 1.5 s pause, then re-serve (`scored` state) |
| Who serves next | The player who lost the point |

---

## Game States

```
waiting → starting → playing → scored → playing (repeat)
                     └───────► finished
```

| State | Description |
|---|---|
| `waiting` | Match pending / Before players connect |
| `starting`| 3.0 s initial countdown before the very first serve |
| `playing` | Ball in motion |
| `scored`  | Point just scored, 1.5 s pause before next serve |
| `finished`| A player reached 11 points |

---

## Restart

- Press `R` when the game is in the `finished` state (local play) to reset all scores and positions.
