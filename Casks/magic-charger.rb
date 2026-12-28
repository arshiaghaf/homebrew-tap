cask "magic-charger" do
  version "2026.1228.3"
  sha256 "6bdbbcf2dbe9aa5f04c35d507b92f12a6ae0ae68a6de819eb07501fabbcc3f25"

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
