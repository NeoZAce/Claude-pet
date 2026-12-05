


https://github.com/user-attachments/assets/cddf847f-e999-4839-909c-21410ec3d115



Claude Pet



A pixel-art desktop pet for Windows. It walks around your desktop, climbs onto open windows, plays ball and types on a tiny keyboard. Launch it again to add another pet in a different color, and the pets will greet, chase, race and play together.

Unofficial fan project, not affiliated with Anthropic. The look is inspired by the Claude Code pixel mascot.

Run

	1. 	Install Python 3 on Windows (check "Add Python to PATH"; tkinter is included).
	2. 	Double-click claude_pet.pyw.
	3. 	Double-click it again to add another pet in a different color (up to 6).

No third-party libraries are needed.

Controls

	•	Click a pet: it jumps and shows a heart.
	•	Drag a pet: pick it up and put it somewhere else; it falls when you let go.
	•	Right-click: open the menu (type, play ball, dance, snack, high-five, race, add another pet, send this one away, quit all, and more).

What it does

	•	Walks, runs, sits, sleeps, blinks, types, dances, snacks and looks around.
	•	Stands on the top edge of other windows, climbs up to them, and jumps between windows.
	•	Pounces on your cursor, follows it, and gets startled when the cursor whips past.
	•	Kicks a little ball around by itself.
	•	With several pets: greeting, high-fives, bumping, tag, races, passing the ball, napping together and typing together.

About window detection

The pet only reads the position and size of other windows through the Windows API, so it can use their top edges as ground. It does not read window contents or titles, send clicks or keystrokes, or move or resize your windows.

Pets communicate through 127.0.0.1:47651 (local machine only). This lets a second launch tell the running copy to add another pet.

Start with Windows

Put a shortcut to claude_pet(4).pyw in the shell:startup folder.

License

MIT
