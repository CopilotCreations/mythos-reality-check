#!/usr/bin/env python3
"""
MythOS - Application Entry Point

An operating system simulation for imaginary hardware with unreliable
and adversarial properties where reality itself cannot be trusted.
"""

import argparse
import sys

from src.shell import MythOSShell
from src.kernel import Kernel
from src.hardware import HardwareManager


def main() -> int:
    """Main entry point for MythOS.

    Parses command-line arguments and starts MythOS in one of three modes:
    single command execution, script execution, or interactive shell.

    Returns:
        int: Exit code (0 for success, 1 for error).
    """
    parser = argparse.ArgumentParser(
        description="MythOS - An OS for Unreliable Hardware",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py                    Start interactive shell
  python run.py -c "status"        Run single command
  python run.py -s script.myth     Run script file
  python run.py --seed 42          Use reproducible randomness
        """
    )
    
    parser.add_argument(
        "-c", "--command",
        type=str,
        help="Execute a single command and exit"
    )
    
    parser.add_argument(
        "-s", "--script",
        type=str,
        help="Execute commands from a script file"
    )
    
    parser.add_argument(
        "--seed",
        type=int,
        help="Random seed for reproducible behavior"
    )
    
    parser.add_argument(
        "--cpu-failure-rate",
        type=float,
        default=0.05,
        help="CPU instruction failure rate (default: 0.05)"
    )
    
    parser.add_argument(
        "--memory-corruption-rate",
        type=float,
        default=0.03,
        help="Memory corruption rate (default: 0.03)"
    )
    
    parser.add_argument(
        "--clock-anomaly-rate",
        type=float,
        default=0.08,
        help="Clock anomaly rate (default: 0.08)"
    )
    
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress banner in interactive mode"
    )
    
    args = parser.parse_args()
    
    hardware = HardwareManager()
    hardware.cpu.failure_rate = args.cpu_failure_rate
    hardware.memory.corruption_rate = args.memory_corruption_rate
    hardware.clock.anomaly_rate = args.clock_anomaly_rate
    
    if args.seed is not None:
        hardware.set_seed(args.seed)
    
    kernel = Kernel(hardware=hardware)
    shell = MythOSShell(kernel=kernel)
    
    if args.command:
        output = shell.run_command(args.command)
        if output:
            print(output)
        return 0
    
    if args.script:
        try:
            with open(args.script, "r") as f:
                script = f.read()
            outputs = shell.run_script(script)
            for output in outputs:
                if output:
                    print(output)
            return 0
        except FileNotFoundError:
            print(f"Error: Script file not found: {args.script}", file=sys.stderr)
            return 1
        except Exception as e:
            print(f"Error running script: {e}", file=sys.stderr)
            return 1
    
    try:
        if args.quiet:
            shell.running = True
            while shell.running:
                try:
                    line = input(shell.prompt)
                    command, cmd_args = shell.parse_input(line)
                    output = shell.execute_command(command, cmd_args)
                    if output:
                        print(output)
                except KeyboardInterrupt:
                    print("\nUse 'exit' to quit.")
                except EOFError:
                    print()
                    shell.running = False
            shell.kernel.shutdown()
        else:
            shell.run_interactive()
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
