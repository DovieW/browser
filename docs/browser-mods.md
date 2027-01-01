# Browser Mods standard

**Browser Mods owns every feature decision. The browser supplies capabilities.**

All controls live in the extension. This includes defaults, enablement, shortcut assignments, exceptions, permission explanations, feedback, reset and recovery. A native surface can display an extension action and link to its settings. Never add a second preference, a browser setup step or a launch flag for a mod. Browser security policy remains authoritative.

## Classify a request

Choose one primary type by the outcome. Split independent changes into separate issues so they can ship independently.

| Label | Question | Example |
| --- | --- | --- |
| `type:power` | Does an existing operation become faster, more reliable or more capable? | Resume video after a navigation |
| `type:ui` | Is the change limited to presentation or placement? | Add a save button to the toolbar |
| `type:restriction` | Does it require access to an action reserved by the browser? | Assign a reserved shortcut |
| `type:experience` | Does it change the interaction or the order of decisions? | Warn before navigating |

Classify support at the smallest useful level, including individual actions inside a mod.

| Label | Ordinary Chrome | Browser with the capability |
| --- | --- | --- |
| `support:universal` | Full behavior | Same behavior |
| `support:enhanced` | Existing extension workflow | Additional behavior |
| `support:exclusive` | Explain the requirement in the catalog and omit unusable actions from menus | Available when authorized |

Use `priority:pilot` for the current experiment, `priority:next` for near-term improvements and `priority:later` for exploration. Add `review:habits` when a binding changes muscle memory and `review:security` when changing trust or sensitive data flow. Preserve existing shortcuts by default. Provide a portable alternative wherever possible.

## Implementation rules

1. Begin with a reproducible gap. Reuse extension APIs when they suffice. Keep action IDs, rules, history, settings migrations and tests in the extension. A browser patch should supply the smallest missing operation or event.
2. Discover versioned capabilities per profile and platform. Check permission and availability at use. Never infer support from branding. Browser Mods must still start without a host. Avoid background retries and polling.
3. Route an action through one implementation at a time. Preserve unsupported settings. If an enhancement is unavailable, use the existing Chrome behavior where safe. Never silently weaken a requested protection.
4. Browser Mods publishes complete, validated instructions after changes and at startup. The browser may cache only the minimum profile-local instructions needed before the worker wakes. Ignore the cache on missing authority. Disabling a mod must revoke its instructions. An invalid update fails as a unit.
5. Treat all websites and other extensions as untrusted. Check the installed caller, permission, version, operation and bounded payload. Never relay arbitrary messages from web pages, execute arbitrary code or expose a raw input stream. Keep private profiles separate. Block access before returning capabilities.
6. Test ordinary Chrome, enhanced behavior, absent and revoked permission, malformed requests and restart. Include negative tests with a different extension. Record timing and resource impact when performance is the goal. No private endpoints, profiles or personal examples in issues or fixtures.

## Linux pilot protocol v1

The extension uses Chrome's native messaging permission and calls `chrome.runtime.sendNativeMessage` with host `com.doview.browser`. The fork handles that name in process. No separate executable is required. Only the approved store installation in a regular profile is eligible. A development build can trust an explicitly selected unpacked fixture in a disposable profile. The production installation path still needs release validation.

Send `{"version":1,"op":"capabilities"}`. A supported reply is `{"version":1,"capabilities":["recentTabs","chords","deferBackgroundRestore","darkOrigins","backgroundOpeners"]}`. No reply or incompatible version means unavailable.

Replace the complete keyboard and restore configuration with a message such as

```json
{
  "version": 1,
  "op": "configure",
  "recentTabs": true,
  "deferBackgroundRestore": true,
  "chords": {}
}
```

Success returns `{"version":1,"ok":true}`. A rejected configuration returns `ok: false` or a channel error. To reset, send both booleans false and an empty map. Keep configuration device-local. Keep URLs, tab history, credentials and personal identifiers out of this message.

- `recentTabs` maps Ctrl+Tab, Ctrl+Shift+Tab and Ctrl release to `dovie-v1-walk-older`, `dovie-v1-walk-newer` and `dovie-v1-walk-finish` via `chrome.commands.onCommand`. Browser Mods owns ordering, selection and timeout recovery. The ordinary Chrome commands retain their timed behavior.
- `chords` maps keys such as `Ctrl+Alt+Shift+Meta+Y` to declared command names. Use three or four distinct modifiers in that order followed by A–Z. Reserved walk events are excluded. OS shortcuts may take precedence. There is no implicit activeTab grant.
- `deferBackgroundRestore` omits ordinary background tabs from local startup scheduling until selected. Active tabs, pinned tabs, split views and app windows retain normal scheduling. This is a scheduling hint, not a network access control.

The host accepts at most 16 KiB per message and 130 bindings. A breaking semantic change needs a new protocol version. Android must advertise only capabilities it actually implements.

## Site capabilities

Each list is independent. Send only granted entries. Replace the whole list on a change, including an empty list to clear it. Check for each capability separately because older builds can implement only a subset. Both operations use the same v1 success and failure responses. The browser checks live host access again when applying a rule.

| Capability | Request | Effect |
| --- | --- | --- |
| `darkOrigins` | `{"version":1,"op":"setDarkOrigins","origins":["https://example.org"]}` | Send a dark color preference for an exact top-level HTTP or HTTPS origin with an enabled Native Dark rule. |
| `backgroundOpeners` | `{"version":1,"op":"setBackgroundOpeners","hosts":["example.org"]}` | Keep the opener active for eligible new tabs from sites with the explicit return-focus rule. |

Send at most 128 canonical origins or 100 exact hosts per request within the message size limit. Do not send paths, query strings, control labels, wildcards or browsing history. The extension owns rule matching and initial consent. The host checks both HTTP and HTTPS grants for a background opener.

Dark preference affects sites that honor the color-scheme media query. Preserve forced colors, site controls and the extension's brightness checks. Test the first inline script on a light system, including a navigation away and back. Sites that paint their own light theme can still show a bright frame.

An opener rule applies after Chromium permits creation of the tab. It requires a regular window, an active source, a user gesture, a retained opener and a web destination. Preserve popup blocking, existing background requests and links without openers. The ordinary Chrome extension can still restore focus if a foreground tab was created.

For URL rewriting, keep existing declarative network rules for eligible top-level GET requests. Demonstrate a missing case with a request trace before adding a second native path.
