"""Worked example with net weights in whole grams."""
import argparse


def estimate(net_g, unit_g=80, tolerance_g=5):
    if net_g < 0 or unit_g <= 0 or not 0 <= 2 * tolerance_g < unit_g:
        raise ValueError("Check weight, part mass and tolerance")
    nearest = (net_g + unit_g // 2) // unit_g
    return nearest if abs(net_g - nearest * unit_g) <= tolerance_g else None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("net", type=int, nargs="+", help="settled net weights in grams")
    parser.add_argument("--unit", type=int, default=80)
    parser.add_argument("--tolerance", type=int, default=5)
    args = parser.parse_args()
    for mass in args.net:
        try:
            result = estimate(mass, args.unit, args.tolerance)
        except ValueError as err:
            parser.error(str(err))
        print(f"{mass} g", "CHECK" if result is None else f"{result} parts")
