"""Demonstrate workspace-confined filesystem tools.

The example creates and reads files only inside the selected workspace.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

from welvoxdive.filesystem import Workspace, create_workspace_tools


def main() -> None:
    with TemporaryDirectory(prefix="welvoxdive-") as folder:
        workspace = Workspace(Path(folder))
        tools = {
            tool.name: tool
            for tool in create_workspace_tools(workspace)
        }

        print(tools["write_workspace_file"].run({
            "path": "demo/hello.txt",
            "content": "Hello from WelvoxDive!",
        }))

        print("\nRead-back:")
        print(tools["read_workspace_file"].run({
            "path": "demo/hello.txt",
        }))

        print("\nWorkspace listing:")
        print(tools["list_workspace_directory"].run({
            "path": "demo",
        }))


if __name__ == "__main__":
    main()
