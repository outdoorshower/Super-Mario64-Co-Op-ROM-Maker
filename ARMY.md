## Private squad build

Start with the owner's local spiderC package, including karts. Run python3 army_mesh.py with the private f2000.seg memory segment one directory above the source tree. Run sh make-live.sh and python3 army_art.py, then install_robot.py with the fitted base as in the previous release. Run test_army.py with Unicorn. Keep binary assets and backups private.

Squad slots 16–19 share one horizontal roster entry. Down rotates through free members. Up cycles tank, board, helicopter and foot. Hold B for machine guns. Tap B for rockets, grenades, shotgun or tank shells. On foot the tan shotgun allows two assisted jumps per airtime. Z+B fires downward. Only approved regular enemies take hits. Vehicle art, weapon simulations and shotgun physics are independent implementations.

Army code and art occupy 807b3000–807befff. State starts at 807bf200 after web state. Squad meshes and HUD use 807c2000–807cffff via C20000–C2dfff. Preserve the adjacent web buffers and voice bank.

### Wrist attachments

Rebuild army_art.py with the arm pose code. Slots 16–19 draw their equipment at joint 7. The support hand reaches the foregrip or cups the grenade. The original locomotion controls the legs. Carrying a game object frees both hands. The tank and helicopter keep their mounted equipment.

### Flame skates and squad equipment

On foot, press Down with the glider to toggle flame skates. Hold a direction to continue rolling or skating around a wall. Center the stick to brake. Crouch and hold B for charge sounds, then release B. A jumps off a wall. Spin contact damages nearby eligible enemies.

On foot, the tan soldier fires seven pellets with B. Z+B fires down to jump, A+B fires backward to launch forward and R plus the stick aims the marker before firing. Landing resets the two assisted jumps. Vehicles and passengers keep their usual controls.

For the private conversion, run army_mesh.py as above and run squad_voice.py with the big-endian menu RAM capture followed by the matching backup. Keep the two generated asset banks private. The conversion reads the original material groups and the second sound bank. Selection lines are assigned from the transcript, without verified cast metadata.
