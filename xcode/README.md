# Xcode

Use the projects, workspaces, schemes, and test plans you already have in
Xcode. Dagger exposes one build check per shared scheme and one test check
per plan. It runs the tests in parallel on iPhone simulators.

**Preview.** Use the [native Mac CLI and engine](#build-the-preview).
The module needs a [Mac VM with Xcode](#set-up-the-mac).
The full simulator run still needs verification with Xcode 16.4.

## Test your project

Run these commands from the source root. Commit your shared schemes and
test plans. Set the exact Xcode version available on the Mac VM.

```sh
dagger install github.com/dagger/apple/xcode@xcode-dev
dagger module settings xcode xcode-version 16.4
dagger check --xcode -l
dagger check --xcode
```

Workspace commands can also read the Xcode version from `.xcode-version`.
Put the version on one line in the source root. The `xcodeVersion` module
setting takes precedence. Calls that take a source or products directory
directly use the `xcodeVersion` setting.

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
compiled tests. Listing projects and schemes, building a scheme, and compiling
tests use the base Xcode VM. The module uses an installed runtime that matches
the Xcode iOS SDK version, or downloads that version from Apple. To select a
different version, run `dagger module settings xcode simulator-runtime-version 18.5`
with the required version. Dagger can reuse the snapshot for later test runs.
The managed default Mac grants root access. For a custom Mac, use a provider
that supports snapshots and set `allowRoot = true`.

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

If your team supplies a configured Mac, use its [SSH alias](https://github.com/dagger/dagger/blob/shykes/native-macos-prototype/examples/native-mac/README.md#use-a-remote-vm-host)
with `export DAGGER_MAC_HOST=studio`. Replace `studio` with your alias.
Then skip to the version check below. For a local VM, use an Apple silicon Mac.

The VM needs its own Xcode installation. On the Mac that runs the VMs,
follow the [Xcode setup instructions](https://github.com/dagger/dagger/blob/shykes/native-macos-prototype/docs/design/native-macos.md#xcode-setup).
For the example, supply the Xcode 16.4 archive and iOS 18.5 simulator disk
image. Set the installer paths, checksums, and license authorization in
`~/.config/dagger/config.toml` on that Mac. Keep these settings out of the
project.

Check the VM before running the suite. The first run downloads the macOS
image (about 18 GiB for Sequoia), installs Xcode and the simulator runtime,
and saves a VM snapshot. Later runs can reuse it.

```sh
dagger -m core api call mac --xcode-version=16.4 \
  with-exec --args=/usr/bin/xcodebuild,-version stdout
```

If Dagger reports that the image does not provide Xcode, check the version
and the `[machines.xcode]` settings on the VM host.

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
