# Source from Bash. Only the current shell is updated.
export WPK="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
for wpk_part in js/hf/node_modules/.bin js/echo/node_modules/.bin js/tools/node_modules/.bin bin; do
  if [[ -d "$WPK/$wpk_part" && ":$PATH:" != *":$WPK/$wpk_part:"* ]]; then
    export PATH="$WPK/$wpk_part:$PATH"
  fi
done
unset wpk_part
export DO_NOT_TRACK=1 DISABLE_TELEMETRY=1 PONYTAIL_MAP=0 GRAPHIFY_NO_AUTO_REFRESH=1 GRAPHIFY_QUERY_LOG_DISABLE=1
export HYPERFRAMES_NO_TELEMETRY=1 REMOTION_DISABLE_TELEMETRY=1 PAPERCLIP_TELEMETRY_DISABLED=1
export PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_DISABLE_UPDATE=1 PROMPTFOO_DISABLE_SHARING=1 PROMPTFOO_DISABLE_REMOTE_GENERATION=1 PROMPTFOO_DISABLE_REDTEAM_REMOTE_GENERATION=1
export PLAYWRIGHT_BROWSERS_PATH="$WPK/browsers"
if [[ ${WPK_CORE_CHECK:-0} != 1 && -x "$WPK/js/tools/node_modules/.bin/playwright" ]]; then
  wpk_chrome=$(node -p "require(process.env.WPK+'/js/tools/node_modules/playwright').chromium.executablePath()" 2>/dev/null || true)
  if [[ -x "$wpk_chrome" ]]; then
    export HYPERFRAMES_BROWSER_PATH="$wpk_chrome" REMOTION_BROWSER_EXECUTABLE="$wpk_chrome"
  fi
  unset wpk_chrome
fi
