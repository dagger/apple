# Xcode

Run your iOS tests with `dagger check`. Dagger builds the tests once, reads
the test list from Xcode, and runs two batches in parallel on separate iPhone
simulators. Each batch is a Dagger check.

**Preview.** Use the [native Mac CLI and engine](#build-the-preview).
The module needs a [Mac VM with Xcode and an iOS runtime](#set-up-the-mac).
The full simulator run still needs verification with Xcode 16.4.

## Test your project

Run these commands in the directory that contains your `.xcworkspace` or
`.xcodeproj`. Use a shared scheme with tests that run on an iOS simulator.
Include the scheme and its test plan in version control.

```sh
dagger install github.com/dagger/apple/xcode@xcode-dev
dagger module settings xcode xcode-version 16.4
dagger check --xcode
```

Use the exact Xcode version on your VM. If the tests fail, the check returns
a nonzero exit code. Subsequent checks can reuse the compiled tests. They
always run the selected tests again.

Dagger selects a single workspace first, then a project if there is no
workspace. It looks for one shared scheme and uses its default test plan.
If you have several choices, set only the values you need.

```sh
dagger module settings xcode project MyApp.xcworkspace
dagger module settings xcode scheme MyApp
dagger module settings xcode test-plan Smoke
```

Use a path relative to the Dagger workspace root for `project`. Omit the
`.xctestplan` extension from the plan name. To run one batch on one VM,
use `dagger module settings xcode parallelism 1`.

## Inspect a failure

List the tests in the first batch. Then rerun that batch from an interactive
terminal. If the command fails, `-i` opens a shell in the Mac workspace.

```sh
dagger api call xcode batches get --key=1 identifiers
dagger -i check --xcode-batch=1
```

Inspect `products/` and `report/xcodebuild.log` before you exit the shell.
To keep results, start a new run with `reports`. This command exports
results even when tests fail. Use `dagger check` to enforce a passing result.

```sh
results=$(mktemp -d)
dagger api call xcode reports --output="$results"
cat "$results"/*/cases.jsonl
open "$results/1/Tests.xcresult"
```

Each batch directory contains `exit-code` and `xcodebuild.log`. When Xcode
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
dagger check --xcode
```
