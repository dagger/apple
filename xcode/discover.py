"""List Xcode projects, workspaces, shared schemes, and test plans."""

import json
import os
import sys
from pathlib import Path
from xml.etree import ElementTree


def shared_schemes(container):
    schemes = {}
    for path in (container / "xcshareddata" / "xcschemes").glob("*.xcscheme"):
        scheme = ElementTree.parse(path).getroot()
        plans = []
        for plan in scheme.findall("./TestAction/TestPlans/TestPlanReference"):
            reference = plan.get("reference", "").split(":", 1)[-1]
            if reference:
                plans.append(Path(reference).stem)
        if not plans and scheme.findall("./TestAction/Testables/TestableReference"):
            plans.append("")
        schemes[path.stem] = plans
    return schemes


def workspace_projects(workspace):
    root = ElementTree.parse(workspace / "contents.xcworkspacedata").getroot()
    container = workspace.parent

    def walk(group, base):
        for item in group:
            kind, _, path = item.get("location", "group:").partition(":")
            if kind == "group":
                location = base / path
            elif kind == "container":
                location = container / path
            elif kind == "absolute" and Path(path).is_absolute():
                location = Path(path)
            else:
                continue
            if item.tag == "Group":
                yield from walk(item, location)
            elif item.tag == "FileRef" and location.suffix == ".xcodeproj":
                yield Path(os.path.normpath(location))

    return walk(root, container)


def discover(source):
    source = source.resolve()
    projects = {}
    workspaces = []
    for directory, children, files in os.walk(source):
        path = Path(directory)
        children[:] = [
            child
            for child in children
            if child != "xcuserdata"
            and not (path.suffix == ".xcodeproj" and child == "project.xcworkspace")
        ]
        if path.suffix == ".xcodeproj" and "project.pbxproj" in files:
            projects[path] = shared_schemes(path)
        if path.suffix == ".xcworkspace" and "contents.xcworkspacedata" in files:
            workspaces.append(path)

    # A project that belongs to a workspace builds through that workspace.
    # Within a workspace each scheme name resolves once. Prefer workspace
    # definitions, then project definitions in workspace order.
    entries = []
    standalone = set(projects)
    for workspace in sorted(workspaces):
        members = [
            p for p in dict.fromkeys(workspace_projects(workspace)) if p in projects
        ]
        standalone.difference_update(members)
        schemes = shared_schemes(workspace)
        entries.append(entry(source, workspace, None, schemes))
        seen = set(schemes)
        for project in members:
            own = {
                name: plans
                for name, plans in projects[project].items()
                if name not in seen
            }
            entries.append(entry(source, workspace, project, own))
            seen.update(own)
    for project in sorted(standalone):
        entries.append(entry(source, None, project, projects[project]))
    return entries


def entry(source, workspace, project, schemes):
    return {
        "workspace": workspace.relative_to(source).as_posix() if workspace else "",
        "project": project.relative_to(source).as_posix() if project else "",
        "schemes": [
            {"name": name, "plans": plans} for name, plans in sorted(schemes.items())
        ],
    }


if __name__ == "__main__":
    print(json.dumps(discover(Path(sys.argv[1]))))
