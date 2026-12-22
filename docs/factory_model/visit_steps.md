# The visit, step by step

Short version of [capture.md](capture.md). The pictures are renders of the
model; the numbers in them are what the model has now. Bring a 1 m and a
300 mm steel ruler, a caliper, the printed tags, putty and tape.

| Step | What to do | Picture |
|---|---|---|
| 1 | Switch the factory off. Nothing moves until you are done. | |
| 2 | Measure the case outside: 1 m ruler on the frame from the outer corner. For the long side, mark at 1000 and go on with the 300 mm ruler. | [case](img/visit/ruler_2_case.jpg) |
| 3 | Measure the gaps between the plates and from the plates to the frame, each near both ends of the plate. Write the reading beside its name (X1, Y1, ...). | [plan](img/visit/ruler_1_plan.jpg) |
| 4 | How to read one gap: ruler flat on the board, zero end against the frame, eye straight above the plate edge. | [gap](img/visit/ruler_3_gap.jpg) |
| 5 | Measure heights with the ruler standing on the board: belt, rack shelves, suction cup at rest, lid of the PLC box (model: 53.5). Length and width of that box: P1 and P2 in the plan. | [height](img/visit/ruler_4_height.jpg) |
| 6 | Caliper: the small parts of [capture.md](capture.md), and the black square of one printed tag (60 mm if the print is true). | |
| 7 | Lay out the tags: strips of three in front and behind, whole sheets on the table beside, seven small ones on the board. Note which ID is where. The picture from above is turned: the PLC is at the bottom. | [from above](img/visit/tags_1_top.jpg), [oblique](img/visit/tags_2_oblique.jpg) |
| 8 | Switch the factory on for this step and start no order. Turn the pan-tilt camera to 35, -35 (the degrees that the unit reports). By the model it sees tag 35 whole. Save the frame with its position on `i/ptu/pos`: this checks the camera angles of the model. It can read no other tag. Switch the factory off again. | [view of the camera](img/visit/tags_3_camera.jpg) |
| 9 | Leave the 1 m ruler on the frame and take the photo set of [capture.md](capture.md). | |

Photograph every ruler reading with the ruler in the picture.
The scripts that draw the pictures are in `assets/factory_24v/tools/visit/`.
