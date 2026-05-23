# Station Clock — Agent Team Spawn Prompt

Copy-paste this prompt into Claude Code to launch the development team.

---

## Prompt to Use

```
Create an agent team to build the Station Clock Windows application.
The project root is already set up with CLAUDE.md and subagent definitions in .claude/agents/.

Spawn 3 teammates with plan approval required before each makes any changes:

1. Teammate named "settings-architect" using the settings-architect agent type.
   Task: Implement settings.py and settings_dialog.py as described in their agent definition.
   IMPORTANT: Finish and stabilize settings.py FIRST before clock-ui-designer or windows-integrator
   can proceed — message the lead when Settings dataclass is ready.

2. Teammate named "clock-ui-designer" using the clock-ui-designer agent type.
   Task: Implement clock_face.py and clock_window.py.
   Wait for settings-architect to confirm the Settings dataclass is stable, then proceed.

3. Teammate named "windows-integrator" using the windows-integrator agent type.
   Task: Implement windows_utils.py and main.py.
   Wait for settings-architect to confirm Settings is stable, then proceed in parallel with clock-ui-designer.

After all three teammates complete their files, you (the lead) should:
1. Review each file for consistency (imports, method signatures match across files).
2. Fix any integration issues — especially that main.py imports ClockWindow and Settings correctly.
3. Run: pip install pystray Pillow tzdata
4. Run: python main.py to verify the app launches, shows the tray icon, and clock renders.
5. Report any runtime errors back to the relevant teammate to fix.

Approval criteria for plans:
- Reject any plan that hardcodes colors (must use Settings fields).
- Reject any plan that skips the auto-start registry implementation.
- Approve when the plan covers all methods listed in the agent definition's "Interfaces to Implement" section.
```

---

## Team Structure Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    TEAM LEAD                            │
│  - Spawns teammates, assigns tasks                      │
│  - Reviews & approves implementation plans              │
│  - Integrates files, runs final smoke test              │
│  - Fixes cross-file import/API mismatches               │
└──────────┬──────────────┬──────────────┬───────────────┘
           │              │              │
           ▼              ▼              ▼
  ┌─────────────┐ ┌──────────────┐ ┌──────────────────┐
  │  settings-  │ │  clock-ui-   │ │    windows-      │
  │  architect  │ │  designer    │ │    integrator    │
  │             │ │              │ │                  │
  │ settings.py │ │clock_face.py │ │windows_utils.py  │
  │ settings_   │ │clock_window  │ │main.py           │
  │ dialog.py   │ │    .py       │ │                  │
  └──────┬──────┘ └──────┬───────┘ └────────┬─────────┘
         │               │                  │
         └───────────────┴──────────────────┘
               All depend on Settings dataclass
               (settings-architect goes first)
```

## Task Dependencies

```
[1] settings.py stable          ← settings-architect (FIRST)
        │
        ├──► [2] clock_face.py + clock_window.py   ← clock-ui-designer
        │
        └──► [3] windows_utils.py + main.py        ← windows-integrator
                                                      (parallel with task 2)

[4] Integration & smoke test    ← Team Lead (LAST)
```

## Why This Team Structure?

| Decision | Reason |
|----------|--------|
| 3 teammates (not more) | Each owns a clean layer with minimal overlap; 3 is the sweet spot per docs |
| Plan approval required | Prevents wasted work if a teammate misunderstands the color-configurable requirement |
| settings-architect goes first | Both other teammates import `Settings` — unblocking them early maximizes parallel work |
| Lead does integration | Cross-file API consistency is hard to parallelize; single reviewer prevents conflicts |
| Subagent definitions in `.claude/agents/` | Reusable if we need to respawn a teammate; roles are documented for future sessions |

## Prerequisites

Before running the spawn prompt:

```powershell
# Ensure Python 3.10+ is installed
python --version

# Enable agent teams in Claude Code settings
# Add to %APPDATA%\Claude\settings.json:
# { "env": { "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1" } }

# Verify Claude Code version (needs v2.1.32+)
claude --version
```
