# Forest Scout in Godot

This scene uses the bundled Spine skeleton and its straight-alpha texture atlas. It was designed for Godot 4.6 on Windows with the official spine-godot 4.2 GDExtension.

1. Unzip the release package.
2. Download the [official Spine 4.2 GDExtension for Godot 4.6](https://spine-godot.s3.eu-central-1.amazonaws.com/4.2/4.6.1-stable/spine-godot-extension-4.2-4.6.1-stable.zip). Unzip the extension and copy its `bin` folder into `forest-scout/godot` beside `project.godot`. With PowerShell 7, you can also run `pwsh -NoProfile -File .\setup-spine.ps1` from that project folder to download and install it.
3. Open `project.godot` in Godot 4.6.2 and press **F5** after the assets finish importing.

Hold **A / D** or the **left / right arrows**. The scout idles when released, walks in the direction pressed, and faces its last direction when it stops. The label shows the current clip and direction.

The atlas and its PNG are already under `assets/`. The editable skeleton and individual PNGs are in the parent folder of this project. The Spine extension is installed separately. See the [official spine-godot documentation](https://en.esotericsoftware.com/spine-godot) for runtime installation and licensing information.
