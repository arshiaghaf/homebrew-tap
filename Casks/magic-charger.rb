cask "magic-charger" do
  version "2026.1229.1"
  sha256 "d845fecc41cf6c9f1bc14a6943b33d61b8c58c1afd1612ccfab1eb9c82b9e364"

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
