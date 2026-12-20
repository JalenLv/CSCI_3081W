# Video script

About 4:27 at a normal speed (574 words). The limit is 3 to 5 minutes.

## Before you record

**MapViewer**

1. Start it with `Presentation/video/start_demo.sh`. Make the window full size.
2. Uncheck **Open Street Map - Routes**. Fold the **Logs** panel with its arrow button.
3. Type the location `44.97410` and `-93.23732`. Click **Render**, then click **Zoom in** two times.
4. Hold the left mouse button and drag up and to the right, about 200 pixels each way. Stop when you see the river in front and the campus behind it.
5. Practice the switch one time: **Open Street Map - Buildings** off, **Lidar Buildings** on. Then switch back, so the video starts with the guessed buildings.

Don't scroll before the switch. Changing a layer resets the distance, but it keeps the angle.

**Terminal**

Go to `Presentation/video/demo_app` and paste this, but don't press Enter yet:

```bash
./build/bin/print_export build/plugins data/export campus 44.9695 -93.2409 44.9785 -93.2283
```

**Bambu Studio**

Open `Presentation/video/demo_app/data/export/campus.stl` with the P1S printer, PLA and 0.20 mm Standard. Don't slice it yet. Slicing takes about 5 seconds.

**Slides**

Show `video_slides.pdf` full screen. The same words are in the speaker notes of `video_slides.pptx`.

## Slide 1: Opening

*0:00 to 0:26*

Hi, I'm Qiming Lyu. My team turns a map into a model you can 3D print, and my part is the buildings.

GopherGIS guesses how tall they are, so the print doesn't look like the real campus. I measure them with lidar instead, which is laser scans from a plane. Now 592 of 594 buildings have a measured height.

## Slide 2: Bruininks Hall

*0:26 to 0:57*

Take Bruininks Hall. The map says 5 levels. GopherGIS counts 3 meters for each, so it guesses 15.

My first design used lidar and got 29.9. That's too tall, because the building sits on the river bluff. The lidar saw some ground about 4 meters lower, and it measured from there.

So in Design 2 I measure from the average ground. Now it's 25.9 meters, and that matches the raw lidar.

## Slide 3: Four steps

*0:57 to 1:27*

There are four steps. First, measure. The lidar has about 63 points on every square meter. Second, height.

Third, shape. A tool called roofer turns the same points into real roofs. This is Mayo Memorial. Before, it's one big block. After, you can see the tower and the lower wings.

And last, print. Zelin's plugin joins the buildings with the terrain and exports an STL file.

## Slide 4: Two plugins

*1:27 to 1:48*

We built two plugins, and we didn't change the GopherGIS core. The slow lidar work runs offline in Python and writes JSON files. My C++ plugin reads them and makes the buildings.

Then the print plugin picks them up. And the two plugins don't depend on each other.

## Slide 5: UML: which shape?

*1:48 to 2:22*

This is how a building gets its shape. My layer is a normal GopherGIS layer, so the core can load it. For each building it asks a BuildingSource.

RooferSource has the real roofs, and ExtrusionSource makes a block. They are adapters, because each one turns its own data into the same BuildingModel.

CompositeSource keeps them in a list and asks the most detailed one first. So 103 buildings get a real roof and 491 get a block.

## Slide 6: UML: which height?

*2:22 to 2:47*

A block still needs a height, and it's the same idea. HeightResolver has a list of height sources, and each one is a strategy.

It asks lidar first, then the map tag, then a default of 8 meters. The first answer wins, so it's also a chain of responsibility. Only 2 blocks use the default.

## Demo

*2:47 to 4:00*

| Do | Say |
|:--|:--|
| MapViewer, guessed buildings. Don't click yet. | Now let me show you. This is MapViewer, and here is Bruininks Hall by the river. These are the buildings GopherGIS draws by itself. They are all flat boxes, and most of them are too low, because the map often doesn't say how tall they are. |
| Uncheck **Open Street Map - Buildings**. Check **Lidar Buildings**. | I turn those off, and I turn on my layer. Same place, same map. Now the heights are measured and the roofs are real. Bruininks Hall is taller, and the Weisman finally looks like the Weisman. |
| Drag slowly to turn the view. Scroll to get closer. | I can turn it around and get closer. |
| Switch to the terminal. Press Enter on the export command. | Now I export the campus. It's one command, and it takes a few seconds. It puts 110 buildings on the terrain and writes an STL file. |
| Switch to Bambu Studio. Click **Slice plate**. | This is that file in Bambu Studio. I slice it, and it says a bit under 3 hours. So it's ready to print. |

## Slide 7: What I learned

*4:00 to 4:27*

So now the campus prints with its real heights. And what I learned is that a height means nothing until you say where the ground is.

Next I want real roofs for the other 491 buildings. And for more detail later, like windows, I just add one new class at the front of the list. Thank you for watching.
