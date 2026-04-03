# claude-usage-cli

Check your Claude Code API usage from the terminal. Shows 5-hour session limits, 7-day weekly limits, extra usage spend, and pacing — so you know when to slow down or keep going.

```
📊 Claude Code Usage
─────────────────────────────────────────────

⏳ Session (5-hour window)
  Usage: 23.0% [██████░░░░░░░░░░░░░░░░░░░░░░░░]
  Resets: 2026-04-03 13:59

📅 Weekly (7-day window)
  Usage: 19.0% [█████░░░░░░░░░░░░░░░░░░░░░░░░░]
  Period: 2026-03-31 15:00 -> 2026-04-07 15:00
  Time left: 4d 4h

📈 Pace
  Expected: 40.3% (linear) | Actual: 19.0%
  Status: BEHIND by 21.3% — you have headroom
```

## Requirements

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) installed and logged in (`claude login`)
- Python 3.8+
- macOS (uses Keychain for credentials)

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/kinwahlai/claude-usage-cli/main/claude-usage-cli -o ~/.local/bin/claude-usage-cli
chmod +x ~/.local/bin/claude-usage-cli
```

Or clone and symlink:

```bash
git clone https://github.com/kinwahlai/claude-usage-cli.git
ln -s "$(pwd)/claude-usage-cli/claude-usage-cli" ~/.local/bin/claude-usage-cli
```

## Usage

```bash
claude-usage-cli          # show usage dashboard
claude-usage-cli --json   # include raw API response
claude-usage-cli --token  # print OAuth token (use with caution)
claude-usage-cli --help   # show help
```

## How it works

1. Reads your OAuth token from the macOS Keychain (stored by Claude Code)
2. Calls `https://api.anthropic.com/api/oauth/usage`
3. Displays session/weekly utilization with color-coded progress bars and pacing info

No external dependencies — stdlib only.

## License

MIT
