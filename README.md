# arshiaghaf's Homebrew Tap

Homebrew tap for my projects.

## Install

```bash
brew tap arshiaghaf/tap
```

## Install Packages

```bash
# cask
brew install --cask arshiaghaf/tap/<name>

# after tapping
brew install --cask <name>
```

## Packages

### Casks

- `baseline` - Manage and update all the apps installed on your Mac in one app (Apple Silicon only).
- [`magic-charger`](https://github.com/arshiaghaf/magic-charger) - Charging reminders for Magic Keyboard and Magic Mouse (Apple Silicon, macOS 14 or later). Install with `brew install --cask arshiaghaf/tap/magic-charger`.

## Update / Uninstall

```bash
brew update
brew upgrade

brew uninstall --cask arshiaghaf/tap/baseline

# remove user data
brew uninstall --cask --zap arshiaghaf/tap/baseline
```

> [`baseline`](https://github.com/arshiaghaf/baseline) can manage Homebrew app updates and uninstall Homebrew-managed apps for you, including casks from this tap. Baseline itself checks for updates with Sparkle. You can also run `brew upgrade --cask arshiaghaf/tap/baseline` to update a Homebrew installation.

## Notes

- Run `brew info --cask arshiaghaf/tap/<name>` for cask details.
- Baseline 0.13.0 and later releases use a Developer ID-signed, Apple-notarized disk image. Older releases through 0.12.0 remain unsigned and may trigger a macOS Gatekeeper warning.
