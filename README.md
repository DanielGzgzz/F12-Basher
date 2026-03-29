# fbasher

fbasher is a Python-based terminal application that manages and executes bash scripts bound to the F1-F12 keys. It serves as a personal script manager and a quick cheat sheet for your automation tasks. It features an interactive UI and the ability to register these shortcuts globally on Ubuntu.

## Installation

1. Clone this repository or copy the scripts to your preferred location.
2. Ensure you have Python 3 installed.
3. Make `fbasher.py` executable if needed:
   ```bash
   chmod +x fbasher.py
   ```

## Ubuntu Global Keybindings

To make your scripts accessible from anywhere in the OS via the F1-F12 keys, fbasher can automatically configure Ubuntu's global keybindings (using `gsettings` under the hood).

Run the install command:
```bash
./fbasher.py install
```
This will set up the necessary custom keybindings in GNOME.

*(Note: Depending on your specific desktop environment and existing shortcuts, you might need to resolve conflicts if F1-F12 are already assigned to system actions.)*

## Usage

### Interactive UI

To launch the main interactive interface, simply run:
```bash
./fbasher.py
```
*(Or `./fbasher.py run`)*

In the UI:
- **Press F1-F12**: Execute the script bound to that key.
- **Press `b`**: Interactively bind a new script to an F-key. You will be prompted for the F-key (e.g., F1), the path to your shell script, and the directory where it should be executed.
- **Press `q`**: Quit the application.

### Command Line Interface

You can also manage bindings directly from the command line:

- **Setup the environment**: Initialize folders and config files.
  ```bash
  ./fbasher.py setup
  ```
- **Bind a script**:
  ```bash
  ./fbasher.py bind F1 /path/to/my_script.sh /path/to/exec_dir
  ```
- **Execute a script non-interactively**:
  ```bash
  ./fbasher.py exec F1
  ```

## How It Works

- **Configuration**: Settings are stored in `~/.fbasher/config.json`.
- **Scripts Storage**: Scripts bound to keys are copied into a locked directory at `~/.fbasher/scripts/` to prevent accidental deletion or modification. The directory is automatically unlocked when adding new scripts through fbasher and locked again afterward.

## Automation Suggestions (Cheat Sheet)

Here are a few ideas for bash scripts you can bind to your F-keys to boost your productivity:

**1. System Update (e.g., F1):**
```bash
#!/bin/bash
echo "Updating system..."
sudo apt update && sudo apt upgrade -y
echo "Update complete!"
```

**2. Docker Cleanup (e.g., F2):**
```bash
#!/bin/bash
echo "Removing unused Docker containers, networks, images..."
docker system prune -a -f
```

**3. Project Start (e.g., F3):**
```bash
#!/bin/bash
# Example: Start a web dev project
cd ~/Projects/my-cool-app
npm start
```

**4. Quick Backup (e.g., F4):**
```bash
#!/bin/bash
tar -czvf ~/backups/docs_backup_$(date +%F).tar.gz ~/Documents
echo "Backup saved to ~/backups/"
```

**5. Toggle Dark/Light Mode (e.g., F5):**
```bash
#!/bin/bash
# Toggles GNOME theme
CURRENT=$(gsettings get org.gnome.desktop.interface color-scheme)
if [ "$CURRENT" = "'prefer-dark'" ]; then
    gsettings set org.gnome.desktop.interface color-scheme 'default'
else
    gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark'
fi
```
