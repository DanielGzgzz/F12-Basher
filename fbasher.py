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

def bind_script(key, script_path, exec_dir):
    """Binds a script to an F-key."""
    setup_environment() # Ensure environment exists
    if not os.path.isfile(script_path):
        print(f"Error: Script file '{script_path}' not found.")
        raise ValueError("Invalid script path")
    if not os.path.isdir(exec_dir):
        print(f"Error: Execution directory '{exec_dir}' not found.")
        raise ValueError("Invalid execution directory")

    # Normalize key to uppercase (e.g., f1 -> F1)
    key = key.upper()
    if not key.startswith("F") or not key[1:].isdigit() or not (1 <= int(key[1:]) <= 12):
         print("Error: Key must be F1 through F12.")
         raise ValueError("Invalid F-key")

    print(f"Binding {script_path} to {key} to execute in {exec_dir}...")

    # Unlock, copy script, make executable, update config, lock
    try:
        unlock_scripts_folder()

        script_filename = os.path.basename(script_path)
        # Prepend key to make filename unique inside the scripts dir
        dest_filename = f"{key}_{script_filename}"
        dest_path = os.path.join(SCRIPTS_DIR, dest_filename)

        shutil.copy2(script_path, dest_path)
        # Make sure script is executable
        st = os.stat(dest_path)
        os.chmod(dest_path, st.st_mode | stat.S_IEXEC)

        # Update configuration
        config = load_config()
        config[key] = {
            "script_path": dest_path,
            "exec_dir": os.path.abspath(exec_dir)
        }
        save_config(config)

        print(f"Successfully bound {key}.")
    except Exception as e:
        print(f"Error binding script: {e}")
        raise
    finally:
        lock_scripts_folder()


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

        stdscr.addstr(row + 2, 0, "Press F1-F12 to execute, 'b' to bind a script, or 'q' to quit.")
        stdscr.refresh()

        # Wait for user input
        ch = stdscr.getch()

        if ch == ord('q'):
            break
        elif ch == ord('b'):
            curses.endwin()
            print("\n--- Bind a Script ---")
            try:
                key_input = input("Enter F-key (e.g., F1): ").strip()
                script_path_input = input("Enter script path: ").strip()
                exec_dir_input = input("Enter execution directory (leave blank for script directory): ").strip()

                if not exec_dir_input:
                    exec_dir_input = os.path.dirname(os.path.abspath(script_path_input))

                bind_script(key_input, script_path_input, exec_dir_input)
                # Reload config to show new binding
                config = load_config()
            except Exception as e:
                # bind_script already prints the error, so we don't necessarily need to print `e` again
                pass

            input("\nPress Enter to return to fbasher...")
            stdscr.refresh()
            continue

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
    install_parser = subparsers.add_parser("install", help="Install global Ubuntu keyboard shortcuts (F1-F12)")

    exec_parser = subparsers.add_parser("exec", help="Execute a bound script non-interactively")
    exec_parser.add_argument("key", help="F-key bound to the script (e.g., F1)")

    args = parser.parse_args()

    if args.command == "setup":
        setup_environment()
        lock_scripts_folder()
        print("Environment initialized and scripts folder locked.")
    elif args.command == "bind":
        try:
            bind_script(args.key, args.script_path, args.exec_dir)
        except Exception:
            sys.exit(1)

    elif args.command == "install":
        setup_environment()
        print("Installing Ubuntu global keybindings for F1-F12...")
        try:
            # We add bindings to the custom-keybindings list in gsettings
            schema = "org.gnome.settings-daemon.plugins.media-keys"
            key = "custom-keybindings"

            # Read current custom keybindings
            result = subprocess.run(["gsettings", "get", schema, key], capture_output=True, text=True)
            if result.returncode != 0:
                print(f"Error reading current gsettings: {result.stderr}")
                print("Are you running GNOME on Ubuntu?")
                sys.exit(1)

            current_bindings_str = result.stdout.strip()
            # Parse the GVariant array string (e.g., "['/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/']")
            current_bindings = []
            if current_bindings_str != "@as []":
                # Remove brackets and quotes, then split
                cleaned = current_bindings_str.strip("[]")
                if cleaned:
                    current_bindings = [path.strip().strip("'") for path in cleaned.split(",")]

            # Calculate paths for F1-F12
            fbasher_paths = []
            base_path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/fbasher_"

            for i in range(1, 13):
                path = f"{base_path}F{i}/"
                fbasher_paths.append(path)
                if path not in current_bindings:
                    current_bindings.append(path)

            # Format back to GVariant string array format
            new_bindings_str = "[" + ", ".join([f"'{p}'" for p in current_bindings]) + "]"

            # Write new list
            subprocess.run(["gsettings", "set", schema, key, new_bindings_str], check=True)

            # Now configure each custom shortcut
            script_path = os.path.abspath(sys.argv[0])
            for i in range(1, 13):
                f_key = f"F{i}"
                path = f"{base_path}{f_key}/"

                # set name
                subprocess.run(["gsettings", "set", f"{schema}.custom-keybinding:{path}", "name", f"'fbasher {f_key}'"], check=True)
                # set command
                cmd = f"{script_path} exec {f_key}"
                subprocess.run(["gsettings", "set", f"{schema}.custom-keybinding:{path}", "command", f"'{cmd}'"], check=True)
                # set binding (F1-F12 keys are simply 'F1', 'F2', etc. in gsettings)
                subprocess.run(["gsettings", "set", f"{schema}.custom-keybinding:{path}", "binding", f"'{f_key}'"], check=True)

            print("Successfully installed global keybindings.")
        except Exception as e:
            print(f"Error installing keybindings: {e}")
            sys.exit(1)

    elif args.command == "exec":
        setup_environment()
        key = args.key.upper()
        if not key.startswith("F") or not key[1:].isdigit() or not (1 <= int(key[1:]) <= 12):
             print("Error: Key must be F1 through F12.")
             sys.exit(1)
        execute_script(key)

    elif args.command == "run" or args.command is None:
        setup_environment()
        # Default to run UI if no command is specified
        curses.wrapper(run_ui)

if __name__ == "__main__":
    main()
