# Xcode

Use the projects, workspaces, schemes, and test plans you already have in
Xcode. Dagger exposes one build check per shared scheme and one test check
per plan. It runs the tests in parallel on iPhone simulators.

**Preview.** Use the [native Mac CLI and engine](#build-the-preview).
The [Mac provider](#set-up-the-mac) installs Xcode on first use.
The full simulator run still needs verification with Xcode 16.4.

## Test your project

Run these commands from the source root. Commit your shared schemes and
test plans. Select an exact Xcode release. This example uses 16.4.

```sh
dagger install github.com/dagger/apple/xcode@xcode-dev
test -f .xcode-version || echo 16.4 > .xcode-version
dagger check --xcode -l
dagger check --xcode
```

If your project already has a `.xcode-version` file, keep it. To override
the file, run `dagger module settings xcode xcode-version 16.4`. Use this
setting for calls that take a source or products directory directly.

Listing checks reads the project files and shared schemes without starting
a Mac. Running the checks requires a Mac. A failed build or test returns a
nonzero exit code.

If you installed an earlier preview, remove `project`, `scheme`, and
`testPlan` from `[modules.xcode.settings]` in `dagger.toml`. Run
`dagger module update xcode` to refresh the branch in `dagger.lock`.

## Select what to run

Use paths relative to the source root. Use scheme and plan names as they
appear in Xcode. Combine filters to select a plan when several schemes
use the same name.

```sh
dagger check --xcode-project=MyApp.xcodeproj
dagger check --xcode-workspace=Apps.xcworkspace --xcode-scheme=MyApp
dagger check --xcode-scheme=MyApp --xcode-test-plan=Smoke
dagger check --xcode --check=build
dagger check --xcode --check=test
```

Dagger compiles each selected test plan with `build-for-testing`. It can
reuse the compiled products on later runs. The selected tests always run
again. A scheme with inline test targets has a plan named `default`. A
build-only scheme has no test check.

The module prepares an iOS simulator runtime when it first lists or runs
compiled tests. Building a scheme and compiling tests use the base Xcode VM.
The module uses an installed runtime that matches
the Xcode iOS SDK version, or downloads that version from Apple. To select a
different version, run `dagger module settings xcode simulator-runtime-version 18.5`
with the required version. Dagger can reuse the snapshot for later test runs.
The default provider allows this setup. For a custom VM configuration,
enable snapshots and set `allowRoot = true` for `withSystemExec`.

The default is two simulators per plan. To use one simulator per plan,
run `dagger module settings xcode parallelism 1`.

## Explore the project

Standalone projects appear under `projects`. A project in a workspace
appears under that workspace's `projects` and builds with its workspace
dependencies. A scheme appears where it is shared. If the same name occurs
twice in a workspace, the workspace definition takes precedence, then the
first project in workspace order.

```sh
dagger api call xcode workspaces keys
dagger api call xcode workspaces get --key=Apps.xcworkspace projects keys
dagger api call xcode projects keys
dagger api call xcode projects get --key=MyApp.xcodeproj schemes keys
```

Use `targets` to query Xcode on the Mac. For example, inspect a standalone
project's targets and the resolved build settings for one target.

```sh
dagger api call xcode projects get --key=MyApp.xcodeproj targets keys
dagger api call xcode projects get --key=MyApp.xcodeproj \
  targets get --key=MyApp build-settings --configuration=Debug
```

## Inspect a failure

Rerun the failing plan from an interactive terminal. If a Mac command
fails, `-i` opens a shell in its working directory.

```sh
dagger -i check --xcode-scheme=MyApp --xcode-test-plan=Smoke
```

Inspect `products/` and `report/xcodebuild.log` after a test failure.
To keep results, start a new run with `reports`. This command exports
results even when tests fail. Use `dagger check` to enforce a passing result.

```sh
results=$(mktemp -d)
dagger api call xcode projects get --key=MyApp.xcodeproj \
  schemes get --key=MyApp test-plans get --key=Smoke reports --output="$results"
cat "$results"/*/cases.jsonl
open "$results/1/Tests.xcresult"
```

Each simulator directory contains `exit-code` and `xcodebuild.log`. When Xcode
produces a result bundle, Dagger extracts test outcomes to `cases.jsonl` and
screenshots to `attachments/`. For extraction errors, read `xcresulttool.log`.

## Set up the Mac

For local use, run the checks on an Apple silicon Mac. The first run can
download a macOS image (about 18 GiB for Sequoia) and several GiB for Xcode.

1. Review the Xcode license in Dagger. Press `y` to accept or `n` to cancel.
2. If the archive is missing, Dagger opens [Apple Developer](https://developer.apple.com/download/all/) in your browser. Sign in and find the requested Xcode version with the hammer icon. Select **View Details**. Save the `.xip` file in `~/Downloads` with its original name, such as `Xcode_16.4.xip`.
3. Leave the archive unopened. Dagger verifies it and installs Xcode in the VM. It saves a snapshot for later runs.

If you already have the archive in Downloads, Dagger skips the browser.
You do not need to install Xcode on the host or enter your Apple password
in the terminal.

For a [remote VM host](https://github.com/dagger/dagger/blob/shykes/native-macos-prototype/examples/native-mac/README.md#use-a-remote-vm-host)
or CI, run this command once in a terminal on that Mac with the account
that runs the VMs. Leave `DAGGER_MAC_HOST` unset for this step.

```sh
dagger --progress=tty -m core api call mac --xcode-version=16.4 \
  with-exec --args=/usr/bin/xcodebuild,-version stdout
```

On your laptop, set `DAGGER_MAC_HOST` to the SSH alias for the remote Mac.
See [Xcode setup](https://github.com/dagger/dagger/blob/shykes/native-macos-prototype/docs/design/native-macos.md#xcode-setup)
for supported versions and how to supply your own installers.

## Build the preview

If you already have a CLI and engine from [Dagger PR #15333](https://github.com/dagger/dagger/pull/15333),
skip this step. Otherwise, use an existing Dagger installation to build both
from the same commit. Run these commands in one terminal and leave the engine
running.

```sh
git clone --branch shykes/native-macos-prototype https://github.com/dagger/dagger.git
cd dagger
dagger api call cli binary --platform=current -o ./bin/dagger
dagger start engine
```

In a second terminal, replace the path with your checkout. Set these variables
before running any of the project commands.

```sh
export PATH="/absolute/path/to/dagger/bin:$PATH"
export DAGGER_ENGINE=tcp://localhost:1234
```

## Try the sample app

[Counter](../examples/Counter) has a shared scheme, a test plan, and four
UI tests. Each test takes a screenshot. The sample uses this checkout's
Xcode module.

```sh
git clone --branch xcode-dev https://github.com/dagger/apple.git
cd apple/examples/Counter
dagger api call xcode projects get --key=Counter.xcodeproj schemes keys
dagger check --xcode -l
dagger check --xcode-scheme=Counter --xcode-test-plan=Counter
```
