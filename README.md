# Apple development modules for Dagger

Reusable Dagger modules for Apple development workflows.

| Module | Description |
| --- | --- |
| [Swift](swift/README.md) | Build and test cross-platform Swift packages in Linux containers. |
| [Xcode](xcode/README.md) | Run iOS tests in parallel on Mac VMs. Requires the [native Mac prototype](https://github.com/dagger/dagger/pull/15333). |

## Swift

Requires Dagger v1.0.0-beta.22 or later.

```sh
dagger install github.com/dagger/apple/swift
dagger check --swift
```

## Develop the modules

```sh
dagger check --module e2e
dagger check --generated
```
