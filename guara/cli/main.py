import argparse

from guara.cli.commands.replay import replay
from guara.constants import VERSION
from guara.transaction import ReplayError


def create_parser():
    parser = argparse.ArgumentParser(
        description="Guara CLI tool for managing and executing transactions."
    )

    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"Guará {VERSION}",
        help="Inform Guará version.",
    )

    # Create subparsers to handle commands like 'replay'
    subparsers = parser.add_subparsers(
        dest="command", required=True, help="Available commands"
    )

    # Configure the 'replay' subcommand
    replay_parser = subparsers.add_parser(
        "replay", help="Replay transaction executions from a log file or identifier."
    )

    # Add typical arguments for a replay feature (adjust these flags to match your needs)
    replay_parser.add_argument(
        "-f",
        "--file",
        type=str,
        required=True,
        help="Path to the JSON transaction log file to replay.",
    )
    replay_parser.add_argument(
        "-i",
        "--id",
        type=str,
        help="Specific transaction identifier or execution hash to target.",
    )
    resume_group = replay_parser.add_mutually_exclusive_group()
    resume_group.add_argument(
        "-r",
        "--resume",
        dest="resume",
        action="store_true",
        default=True,
        help=(
            "Resume the replay from the selected transaction and continue "
            "through subsequent transactions (default)."
        ),
    )
    resume_group.add_argument(
        "--no-resume",
        dest="resume",
        action="store_false",
        help="Replay only the selected transaction.",
    )
    replay_parser.add_argument(
        "-o",
        "--parameter-overrides",
        type=str,
        help="Path to a JSON file with parameter overrides keyed by transaction identifier.",
    )
    replay_parser.add_argument(
        "-d",
        "--driver",
        type=str,
        help=(
            "Python path to the driver class or factory. Example: drivers:create_driver"
        ),
    )
    return parser


def main(argv=None):
    parser = create_parser()
    args = parser.parse_args(argv)

    if args.command == "replay":
        try:
            return replay(args)
        except (OSError, TypeError, ValueError, ReplayError) as error:
            parser.error(str(error))
