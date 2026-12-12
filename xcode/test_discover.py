"""Exercise Xcode discovery with source files and no Xcode installation."""

import json
import subprocess
import sys
from pathlib import Path

from discover import discover


def write_metadata(root, name, content=""):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_scheme(root, container, name, test_action=""):
    write_metadata(
        root,
        f"{container}/xcshareddata/xcschemes/{name}.xcscheme",
        f"<Scheme>{test_action}</Scheme>",
    )


def test_counter_fixture_cli():
    script = Path(__file__).with_name("discover.py")
    source = script.parent.parent / "examples" / "Counter"
    result = subprocess.check_output([sys.executable, "-B", str(script), str(source)])
    assert json.loads(result) == [
        {
            "workspace": "",
            "project": "Counter.xcodeproj",
            "schemes": [{"name": "Counter", "plans": ["Counter"]}],
        }
    ]


def test_workspace_members_and_schemes(tmp_path):
    workspace = "Work/Apps.xcworkspace"
    parent = "Apps/Phone.xcodeproj"
    nested = "Apps/Modules/Watch.xcodeproj"
    other = "Other.xcodeproj"
    for project in (parent, nested, other):
        write_metadata(tmp_path, f"{project}/project.pbxproj")
    write_metadata(
        tmp_path,
        f"{workspace}/contents.xcworkspacedata",
        """<Workspace>
          <Group name="Apps" location="group:../Apps">
            <FileRef location="group:Phone.xcodeproj"/>
            <Group name="Modules" location="group:Modules">
              <FileRef location="group:Watch.xcodeproj"/>
              <FileRef location="container:../Apps/Phone.xcodeproj"/>
            </Group>
          </Group>
          <FileRef location="group:Missing.xcodeproj"/>
          <FileRef location="group:README.md"/>
        </Workspace>""",
    )
    write_scheme(tmp_path, parent, "Phone")
    write_scheme(tmp_path, nested, "Watch")
    write_scheme(
        tmp_path,
        workspace,
        "Phone",
        """<TestAction><TestPlans>
          <TestPlanReference reference="container:Checks/UI Tests.xctestplan" default="YES"/>
          <TestPlanReference reference="container:Checks/Smoke.xctestplan"/>
        </TestPlans></TestAction>""",
    )
    write_scheme(tmp_path, workspace, "Combined")

    # The workspace owns Phone. It must not also run as a project check.
    owner, app, watch, standalone = discover(tmp_path)
    assert owner == {
        "workspace": workspace,
        "project": "",
        "schemes": [
            {"name": "Combined", "plans": []},
            {"name": "Phone", "plans": ["UI Tests", "Smoke"]},
        ],
    }
    assert app == {"workspace": workspace, "project": parent, "schemes": []}
    assert watch == {
        "workspace": workspace,
        "project": nested,
        "schemes": [{"name": "Watch", "plans": []}],
    }
    assert standalone == {"workspace": "", "project": other, "schemes": []}


def test_implicit_workspace_user_data_and_legacy_tests(tmp_path):
    project = "App.xcodeproj"
    write_metadata(tmp_path, f"{project}/project.pbxproj")
    write_metadata(
        tmp_path,
        f"{project}/project.xcworkspace/contents.xcworkspacedata",
        '<Workspace><FileRef location="self:"/></Workspace>',
    )
    write_scheme(tmp_path, f"{project}/project.xcworkspace", "Implicit")
    write_metadata(
        tmp_path,
        f"{project}/xcuserdata/Sam.xcuserdatad/xcschemes/Private.xcscheme",
        "<Scheme/>",
    )
    write_scheme(tmp_path, project, "Build", "<TestAction><Testables/></TestAction>")
    write_scheme(
        tmp_path,
        project,
        "Legacy",
        """<TestAction><Testables>
          <TestableReference skipped="NO"><BuildableReference/></TestableReference>
        </Testables></TestAction>""",
    )

    [app] = discover(tmp_path)
    assert app["schemes"] == [
        {"name": "Build", "plans": []},
        {"name": "Legacy", "plans": [""]},
    ]
