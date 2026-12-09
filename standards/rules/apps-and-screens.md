# Rules: apps and screens

For any project that ships screens (a mobile app, a web app, a desktop app). Questions for the
owner go through the orchestrator. When the project uses the harness, `.kit/harness/docs/app-ui.md`
has the reasons and an example config plugin.

## 1. Sign-in buttons use the provider's own design

Use each identity provider's own styled button: Apple's `AppleAuthenticationButton` (or the
platform's native Sign in with Apple button), and Google's button with the four-colour "G" and
the words "Sign in with Google". Pick the provider's light or dark variant from the app's current
theme. Never restyle them in the app's brand colours, fonts or shapes.

## 2. Native capabilities sit behind a switch

A capability that needs a paid developer account or a special entitlement (for example Sign in
with Apple) is gated by one app-config switch (for example `ios.usesAppleSignIn` in an Expo
`app.json`). The same switch shows the feature in the UI, and a config plugin strips the
entitlement from the build when it is off, so a build signed without the paid team still signs.

## 3. Room around the notch

List and form screens get extra room beyond the safe-area inset on any side that has one, from
one shared padding helper. Full-bleed screens (a game table, video, maps) keep their own layout
and handle the insets themselves.

## 4. One control per action

No duplicate buttons. An action that is in a menu has no second standalone button on the same
screen.

## 5. Screens that do not fill the window

On a large window, anchor the header at the top, put the content directly below it, and leave
the spare room at the bottom. Never float the whole form in the middle of the window.

## 6. Check UI changes visually before pushing

Before any push that changes the UI, take screenshots locally at a phone size, the smallest
supported size and a desktop size (`.kit/template/tools/browser/` can take them for a web build).
Look at every screenshot in every theme, the light theme included, before reporting the change
as done. This is the local half of rendered-output-and-design.md rule 7.
