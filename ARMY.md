## Private squad build

Start with the owner's local spiderC package, including karts. Run python3 army_mesh.py with the private f2000.seg memory segment one directory above the source tree. Run sh make-live.sh and python3 army_art.py, then install_robot.py with the fitted base as in the previous release. Run test_army.py with Unicorn. Keep binary assets and backups private.

Squad slots 16–19 share one horizontal roster entry. Down rotates through free members. Up cycles tank, board, helicopter and foot. Hold B for machine guns. Tap B for rockets, grenades, shotgun or tank shells. On foot the tan shotgun gives one boost per airtime. Airborne Z+B fires downward. Only approved regular enemies take hits. Vehicle art, weapon simulations and shotgun physics are independent implementations.

Army code and art occupy 807b3000–807befff. State starts at 807bf200 after web state. Squad meshes and HUD use 807c2000–807cffff via C20000–C2dfff. Preserve the adjacent web buffers and voice bank.
