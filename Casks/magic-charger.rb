cask "magic-charger" do
  version "0.1.0"
  sha256 "bd0196881d0b29e0acb68d9419c51d6daa9f4a99dfec9716cc1a4c90e94b2772"

  url "https://github.com/arshiaghaf/magic-charger/releases/download/v#{version}/Magic-Charger-#{version}.dmg"
  name "Magic Charger"
  desc "Charging notifications for Magic Keyboard and Magic Mouse"
  homepage "https://github.com/arshiaghaf/magic-charger"

  livecheck do
    url :url
    strategy :github_latest
  end

  auto_updates true
  depends_on arch: :arm64
  depends_on macos: :sonoma

  app "Magic Charger.app"

  uninstall quit: "co.arshia.magiccharger"

  zap trash: [
    "~/Library/Caches/co.arshia.magiccharger",
    "~/Library/Preferences/co.arshia.magiccharger.plist",
    "~/Library/Saved Application State/co.arshia.magiccharger.savedState",
  ]
end
