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

## Update / Uninstall

```bash
brew update
brew upgrade

brew uninstall --cask arshiaghaf/tap/baseline

# remove user data
brew uninstall --cask --zap arshiaghaf/tap/baseline
```

> [`baseline`](https://github.com/arshiaghaf/baseline) can manage Homebrew app updates and uninstall Homebrew-managed apps for you, including casks from this tap.

## Notes

- Run `brew info --cask arshiaghaf/tap/<name>` for cask details.
- Baseline 0.13.0 and later releases use a Developer ID-signed, Apple-notarized disk image. Older releases through 0.12.0 remain unsigned and may trigger a macOS Gatekeeper warning.
