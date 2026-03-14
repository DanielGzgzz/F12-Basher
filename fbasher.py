#!/usr/bin/env python3
import argparse
import curses
import os
import sys
import json
import shutil
import stat
import subprocess

CONFIG_DIR = os.path.expanduser("~/.fbasher")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
SCRIPTS_DIR = os.path.join(CONFIG_DIR, "scripts")

def setup_environment():
    """Initializes the configuration directory and files if they don't exist."""
    if not os.path.exists(CONFIG_DIR):
        os.makedirs(CONFIG_DIR)

    if not os.path.exists(SCRIPTS_DIR):
        os.makedirs(SCRIPTS_DIR)
        lock_scripts_folder()

    if not os.path.exists(CONFIG_FILE):
        default_config = {}
        with open(CONFIG_FILE, 'w') as f:
            json.dump(default_config, f, indent=4)

def lock_scripts_folder():
    """Locks the scripts folder to make it immovable/unerasable by normal means."""
    if os.path.exists(SCRIPTS_DIR):
        # 0o555 gives read and execute permissions (r-xr-xr-x), removing write permission
        os.chmod(SCRIPTS_DIR, 0o555)

def unlock_scripts_folder():
    """Unlocks the scripts folder to allow adding/modifying scripts."""
    if os.path.exists(SCRIPTS_DIR):
        # 0o755 gives read, write, and execute permissions (rwxr-xr-x)
        os.chmod(SCRIPTS_DIR, 0o755)

def load_config():
    """Loads the configuration from the JSON file."""
    if not os.path.exists(CONFIG_FILE):
        return {}
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def save_config(config):
    """Saves the configuration to the JSON file."""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=4)

def execute_script(key):
    """Executes the script bound to the given key."""
    config = load_config()
    if key not in config:
        print(f"No script bound to {key}")
        return

    script_info = config[key]
    script_path = script_info["script_path"]
    exec_dir = script_info["exec_dir"]

    if not os.path.exists(script_path):
        print(f"Script file not found: {script_path}")
        return
    if not os.path.exists(exec_dir):
        print(f"Execution directory not found: {exec_dir}")
        return

    print(f"\nExecuting {key}: {script_path} in {exec_dir}...")
    try:
        subprocess.run([script_path], cwd=exec_dir)
        print(f"Finished executing {key}.")
    except Exception as e:
        print(f"Execution failed: {e}")

def run_ui(stdscr):
    """Runs the main curses UI event loop."""
    curses.curs_set(0) # Hide cursor
    stdscr.clear()

    config = load_config()

    while True:
        stdscr.clear()
        stdscr.addstr(0, 0, "fbasher - Terminal bash script manager", curses.A_BOLD)
        stdscr.addstr(1, 0, "-" * 40)

        row = 3
        for i in range(1, 13):
            key_name = f"F{i}"
            if key_name in config:
                script_path = config[key_name]["script_path"]
                exec_dir = config[key_name]["exec_dir"]
                stdscr.addstr(row, 0, f"{key_name}: {os.path.basename(script_path)} (cwd: {exec_dir})")
            else:
                stdscr.addstr(row, 0, f"{key_name}: [Unbound]")
            row += 1

        stdscr.addstr(row + 2, 0, "Press F1-F12 to execute, or 'q' to quit.")
        stdscr.refresh()

        # Wait for user input
        ch = stdscr.getch()

        if ch == ord('q'):
            break

        # Map curses key constants to F1-F12 string
        f_key = None
        if getattr(curses, "KEY_F1", None) and getattr(curses, "KEY_F12", None):
            if curses.KEY_F1 <= ch <= curses.KEY_F12:
                f_key = f"F{ch - curses.KEY_F1 + 1}"

        if f_key:
            # We must restore terminal mode to let the subprocess print output
            curses.endwin()

            # Execute script
            execute_script(f_key)

            # Pause to read output before returning to curses UI
            input("\nPress Enter to return to fbasher...")

            # Re-initialize curses terminal after subprocess finishes
            stdscr.refresh()

def main():
    parser = argparse.ArgumentParser(description="fbasher - Terminal program to manage and execute bash scripts bound to F1-F12 keys")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    bind_parser = subparsers.add_parser("bind", help="Bind a bash script to an F-key")
    bind_parser.add_argument("key", help="F-key to bind (e.g., F1, F2... F12)")
    bind_parser.add_argument("script_path", help="Path to the bash script")
    bind_parser.add_argument("exec_dir", help="Directory where the script should be executed")

    run_parser = subparsers.add_parser("run", help="Start the fbasher terminal UI")
    setup_parser = subparsers.add_parser("setup", help="Initialize the configuration")

    args = parser.parse_args()

    if args.command == "setup":
        setup_environment()
        lock_scripts_folder()
        print("Environment initialized and scripts folder locked.")
    elif args.command == "bind":
        setup_environment() # Ensure environment exists
        if not os.path.isfile(args.script_path):
            print(f"Error: Script file '{args.script_path}' not found.")
            sys.exit(1)
        if not os.path.isdir(args.exec_dir):
            print(f"Error: Execution directory '{args.exec_dir}' not found.")
            sys.exit(1)

        # Normalize key to uppercase (e.g., f1 -> F1)
        key = args.key.upper()
        if not key.startswith("F") or not key[1:].isdigit() or not (1 <= int(key[1:]) <= 12):
             print("Error: Key must be F1 through F12.")
             sys.exit(1)

        print(f"Binding {args.script_path} to {key} to execute in {args.exec_dir}...")

        # Unlock, copy script, make executable, update config, lock
        try:
            unlock_scripts_folder()

            script_filename = os.path.basename(args.script_path)
            # Prepend key to make filename unique inside the scripts dir
            dest_filename = f"{key}_{script_filename}"
            dest_path = os.path.join(SCRIPTS_DIR, dest_filename)

            shutil.copy2(args.script_path, dest_path)
            # Make sure script is executable
            st = os.stat(dest_path)
            os.chmod(dest_path, st.st_mode | stat.S_IEXEC)

            # Update configuration
            config = load_config()
            config[key] = {
                "script_path": dest_path,
                "exec_dir": os.path.abspath(args.exec_dir)
            }
            save_config(config)

            print(f"Successfully bound {key}.")
        except Exception as e:
            print(f"Error binding script: {e}")
            sys.exit(1)
        finally:
            lock_scripts_folder()

    elif args.command == "run" or args.command is None:
        setup_environment()
        # Default to run UI if no command is specified
        curses.wrapper(run_ui)

if __name__ == "__main__":
    main()
