#!/usr/bin/env python3
"""
gstreamer-tutor: An interactive CLI app that teaches you GStreamer VIDEO pipelines.
Quiz-based — no GStreamer installation required. Just Python 3.6+.
"""

import os
import sys
import shutil
import textwrap
import random

# ─── Colors ───────────────────────────────────────────────────────────────────

class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    UNDER   = "\033[4m"
    RED     = "\033[31m"
    GREEN   = "\033[32m"
    YELLOW  = "\033[33m"
    BLUE    = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN    = "\033[36m"
    WHITE   = "\033[37m"
    BG_GREEN  = "\033[42m"
    BG_RED    = "\033[41m"
    BG_BLUE   = "\033[44m"
    BG_YELLOW = "\033[43m"

def colored(text, *codes):
    return "".join(codes) + text + C.RESET

def banner():
    art = r"""
   ╔══════════════════════════════════════════════════════════╗
   ║                                                          ║
   ║    __ _ ___| |_ _ __ ___  __ _ _ __ ___   ___ _ __      ║
   ║   / _` / __| __| '__/ _ \/ _` | '_ ` _ \ / _ \ '__|     ║
   ║  | (_| \__ \ |_| | |  __/ (_| | | | | | |  __/ |        ║
   ║   \__, |___/\__|_|  \___|\__,_|_| |_| |_|\___|_|        ║
   ║   |___/                                                   ║
   ║                                                          ║
   ║        Interactive GStreamer Video Pipeline Tutor         ║
   ╚══════════════════════════════════════════════════════════╝
"""
    print(colored(art, C.CYAN, C.BOLD))


# ─── Simulated GStreamer Outputs ─────────────────────────────────────────────

SIM_OUTPUTS = {
    "basic_playing": textwrap.dedent("""\
        Setting pipeline to PAUSED ...
        Pipeline is PREROLLING ...
        Pipeline is PREROLLED ...
        Setting pipeline to PLAYING ...
        New clock: GstSystemClock
        Got EOS from element "pipeline0".
        Execution ended after 0:00:10.004532000
        Setting pipeline to NULL ...
        Freeing pipeline ..."""),

    "pattern_ball": textwrap.dedent("""\
        Setting pipeline to PAUSED ...
        Pipeline is PREROLLING ...
        Redistribute latency...
        Pipeline is PREROLLED ...
        Setting pipeline to PLAYING ...
        New clock: GstSystemClock
        [A window appears showing a bouncing ball on a black background]"""),

    "inspect_videotestsrc": textwrap.dedent("""\
        Factory Details:
          Rank:         none (0)
          Long-name:    Video test source
          Klass:        Source/Video
          Description:  Creates a test video stream

        Pad Templates:
          SRC template: 'src'
            Availability: Always
            Capabilities:
              video/x-raw
                format: { (string)I420, (string)YV12, (string)YUY2,
                          (string)UYVY, (string)AYUV, (string)RGBx,
                          (string)BGRx, (string)xRGB, (string)xBGR,
                          (string)RGBA, (string)BGRA, (string)ARGB,
                          (string)RGB, (string)BGR, (string)Y41B,
                          (string)Y42B, (string)YVYU, ... }
                width: [ 1, 2147483647 ]
                height: [ 1, 2147483647 ]
                framerate: [ 0/1, 2147483647/1 ]

        Element Properties:
          pattern   : Type of test pattern to generate
                      Enum "GstVideoTestSrcPattern"
                        (0): smpte    - SMPTE 100%% color bars
                        (1): snow     - Random (television snow)
                        (2): black    - 100%% Black
                        (18): ball    - Moving ball
                        (13): circular - Circular
                      Default: 0, "smpte"
          is-live   : Whether to act as a live source
                      Boolean. Default: false"""),

    "file_pipeline": textwrap.dedent("""\
        Setting pipeline to PAUSED ...
        Pipeline is PREROLLING ...
        Redistribute latency...
        /GstPipeline:pipeline0/GstDecodeBin:decodebin0/GstH264Parse:h264parse0:
          Received caps: video/x-h264, stream-format=avc, alignment=au,
            level=(string)3.1, profile=(string)high, width=1920, height=1080
        Pipeline is PREROLLED ...
        Setting pipeline to PLAYING ...
        New clock: GstSystemClock"""),

    "caps_negotiation": textwrap.dedent("""\
        Setting pipeline to PAUSED ...
        Pipeline is PREROLLING ...
        /GstPipeline:pipeline0/GstCapsFilter:capsfilter0.GstPad:src:
          caps = video/x-raw, format=(string)I420, width=(int)640,
            height=(int)480, framerate=(fraction)30/1
        Pipeline is PREROLLED ...
        Setting pipeline to PLAYING ...
        New clock: GstSystemClock"""),

    "encoding_pipeline": textwrap.dedent("""\
        Setting pipeline to PAUSED ...
        Pipeline is PREROLLING ...
        Redistribute latency...
        Pipeline is PREROLLED ...
        Setting pipeline to PLAYING ...
        New clock: GstSystemClock
        Progress: (open) Opening "out.mp4"
        Progress: (connect) Connecting...
        Progress: (negotiate) Negotiating formats...
        Progress: (request) Sending data...
        Got EOS from element "pipeline0".
        Execution ended after 0:00:05.239847000
        Setting pipeline to NULL ...
        Freeing pipeline ..."""),

    "compositor_output": textwrap.dedent("""\
        Setting pipeline to PAUSED ...
        Pipeline is PREROLLING ...
        Redistribute latency...
        /GstPipeline:pipeline0/GstCompositor:compositor0:
          Negotiated caps: video/x-raw, format=I420, width=1280, height=720
        Pipeline is PREROLLED ...
        Setting pipeline to PLAYING ...
        New clock: GstSystemClock
        [Window shows two video streams composited together]"""),

    "rtp_streaming": textwrap.dedent("""\
        Setting pipeline to PAUSED ...
        Pipeline is PREROLLING ...
        Pipeline is PREROLLED ...
        Setting pipeline to PLAYING ...
        New clock: GstSystemClock
        [Streaming raw video via RTP to 127.0.0.1:5004]
        [Use receiver pipeline to view the stream]"""),
}


# ─── Lessons ──────────────────────────────────────────────────────────────────

LESSONS = [
    # ── Module 1: Pipeline Fundamentals ──
    {
        "module": "Pipeline Fundamentals",
        "title": "Your First Pipeline",
        "explanation": f"""
{colored("GStreamer", C.YELLOW, C.BOLD)} builds media pipelines by connecting {colored("elements", C.GREEN, C.BOLD)} together.

Every pipeline has at least:
  - A {colored("source", C.GREEN)} element (where data comes from)
  - A {colored("sink", C.CYAN)} element (where data goes)

Elements are connected with the {colored("!", C.YELLOW, C.BOLD)} (exclamation mark) link operator.

{colored("Syntax:", C.BOLD)}  gst-launch-1.0 {colored("SOURCE", C.GREEN)} {colored("!", C.YELLOW)} {colored("SINK", C.CYAN)}

The command-line tool {colored("gst-launch-1.0", C.YELLOW)} runs a pipeline from a text description.
A {colored("videotestsrc", C.GREEN)} generates test video patterns.
An {colored("autovideosink", C.CYAN)} automatically picks the best video display for your system.
""",
        "sim_output": SIM_OUTPUTS["basic_playing"],
        "task": "Write a gst-launch-1.0 command that displays a test video pattern on screen using a test source and auto video sink.",
        "hint1": "You need a source that generates test video patterns, connected to a sink that auto-detects your display system. Think: where does video come from? where does it go?",
        "hint2": "The source element is called 'videotestsrc' and the sink is 'autovideosink'. Connect them with the ! operator.",
        "check": lambda answer, _: "videotestsrc" in answer and "autovideosink" in answer and "!" in answer and "gst-launch" in answer,
        "answer": "gst-launch-1.0 videotestsrc ! autovideosink",
    },
    {
        "module": "Pipeline Fundamentals",
        "title": "Element Properties",
        "explanation": f"""
Elements have {colored("properties", C.YELLOW, C.BOLD)} that modify their behavior.

{colored("Syntax:", C.BOLD)}  element {colored("property=value", C.GREEN)}

For example, {colored("videotestsrc", C.GREEN)} has a {colored("pattern", C.YELLOW)} property:
  {colored("pattern=0", C.DIM)}    SMPTE color bars (default)
  {colored("pattern=snow", C.DIM)} Random TV snow
  {colored("pattern=ball", C.DIM)} A bouncing ball
  {colored("pattern=circular", C.DIM)} Circular pattern

Properties are set right after the element name, before the ! link.

Simulated output with pattern=ball:
{colored(SIM_OUTPUTS["pattern_ball"], C.DIM)}
""",
        "sim_output": SIM_OUTPUTS["pattern_ball"],
        "task": "Write a pipeline that shows a bouncing ball pattern. Set the pattern property to 'ball' on the test source.",
        "hint1": "Element properties go right after the element name. You need to tell the test source to generate a ball pattern instead of the default color bars.",
        "hint2": "Use 'videotestsrc pattern=ball' as your source, then link to autovideosink with the ! operator.",
        "check": lambda answer, _: "videotestsrc" in answer and "pattern=ball" in answer and "autovideosink" in answer and "!" in answer,
        "answer": "gst-launch-1.0 videotestsrc pattern=ball ! autovideosink",
    },
    {
        "module": "Pipeline Fundamentals",
        "title": "The Pipeline Graph",
        "explanation": f"""
Every GStreamer element has {colored("pads", C.YELLOW, C.BOLD)} — connection points for data flow:

  {colored("src pad", C.GREEN)}  = output (data flows OUT of the element)
  {colored("sink pad", C.CYAN)} = input (data flows INTO the element)

A source element has only a {colored("src pad", C.GREEN)}.
A sink element has only a {colored("sink pad", C.CYAN)}.
A filter has both: {colored("sink pad", C.CYAN)} (in) -> processing -> {colored("src pad", C.GREEN)} (out).

Data always flows:  {colored("src pad", C.GREEN)} --> {colored("sink pad", C.CYAN)}

The tool {colored("gst-inspect-1.0", C.YELLOW, C.BOLD)} shows you everything about an element:
its pads, properties, capabilities (caps), and more.

Example output of gst-inspect-1.0 videotestsrc (abbreviated):
{colored(SIM_OUTPUTS["inspect_videotestsrc"][:400] + "...", C.DIM)}
""",
        "sim_output": SIM_OUTPUTS["inspect_videotestsrc"],
        "task": "What is the name of the tool used to inspect GStreamer element details, pads, and properties? (Just type the tool name)",
        "hint1": "GStreamer has a command-line inspection tool that shows you all the details about any element — its pads, properties, and capabilities.",
        "hint2": "The tool starts with 'gst-inspect' and has a version suffix. It was mentioned in the explanation above.",
        "check": lambda answer, _: "gst-inspect" in answer.lower(),
        "answer": "gst-inspect-1.0",
    },

    # ── Module 2: Video Sources ──
    {
        "module": "Video Sources",
        "title": "Test Patterns",
        "explanation": f"""
{colored("videotestsrc", C.GREEN, C.BOLD)} is your go-to element for testing pipelines.

It supports many patterns via the {colored("pattern", C.YELLOW)} property:

  {colored("smpte", C.GREEN)}       SMPTE 100%% color bars (the classic TV test)
  {colored("snow", C.GREEN)}        Random noise (like old TV static)
  {colored("black", C.GREEN)}       Solid black
  {colored("white", C.GREEN)}       Solid white
  {colored("red", C.GREEN)}         Solid red
  {colored("green", C.GREEN)}       Solid green
  {colored("blue", C.GREEN)}        Solid blue
  {colored("ball", C.GREEN)}        Bouncing ball animation
  {colored("circular", C.GREEN)}    Circular scope pattern
  {colored("checkers-8", C.GREEN)}  Checkerboard with 8-pixel squares

You can also limit how long it runs with {colored("num-buffers", C.YELLOW)}:
  videotestsrc num-buffers=300 ! ...  (stops after 300 frames)
""",
        "sim_output": SIM_OUTPUTS["basic_playing"],
        "task": "Write a pipeline that generates TV snow (random noise) and displays it. Use the correct pattern property value.",
        "hint1": "You need the test source element with its pattern set to the value that produces random television-like static noise.",
        "hint2": "Use 'videotestsrc pattern=snow' as your source. Link to autovideosink.",
        "check": lambda answer, _: "videotestsrc" in answer and "pattern=snow" in answer and "autovideosink" in answer and "!" in answer,
        "answer": "gst-launch-1.0 videotestsrc pattern=snow ! autovideosink",
    },
    {
        "module": "Video Sources",
        "title": "Playing a File",
        "explanation": f"""
To play a video file, you need three things:
  1. {colored("filesrc", C.GREEN)} — reads raw bytes from disk
  2. {colored("decodebin", C.YELLOW)} — auto-detects the codec and decodes it
  3. {colored("autovideosink", C.CYAN)} — displays the decoded video

{colored("filesrc", C.GREEN)} has a {colored("location", C.YELLOW)} property for the file path.

{colored("decodebin", C.YELLOW, C.BOLD)} is magical — it automatically figures out whether the file
is H.264, VP8, MPEG-2, etc., and creates the right decoder chain.

Simulated output when playing an H.264 file:
{colored(SIM_OUTPUTS["file_pipeline"], C.DIM)}
""",
        "sim_output": SIM_OUTPUTS["file_pipeline"],
        "task": "Write a pipeline to play the file 'video.mp4' using filesrc, automatic decoding, and auto display.",
        "hint1": "You need three elements chained together: one to read the file from disk, one to automatically detect and decode the codec, and one to display the result.",
        "hint2": "Chain: filesrc location=video.mp4 ! decodebin ! autovideosink. The filesrc needs the location property set.",
        "check": lambda answer, _: "filesrc" in answer and "location" in answer and "video.mp4" in answer and "decodebin" in answer and "autovideosink" in answer,
        "answer": "gst-launch-1.0 filesrc location=video.mp4 ! decodebin ! autovideosink",
    },
    {
        "module": "Video Sources",
        "title": "URI Playback",
        "explanation": f"""
GStreamer provides higher-level elements for playing URIs:

{colored("uridecodebin", C.GREEN, C.BOLD)} — Takes a URI, handles downloading/reading AND decoding.
  Supports file://, http://, https://, and more.

{colored("playbin", C.YELLOW, C.BOLD)} — Even higher level: takes a URI, does EVERYTHING.
  It auto-creates source, decoder, AND sink internally.
  It is an all-in-one playback solution.

{colored("uridecodebin", C.GREEN)} example:
  gst-launch-1.0 uridecodebin uri=file:///home/user/video.mp4 ! autovideosink

{colored("playbin", C.YELLOW)} example (note: no ! needed, it creates its own sink):
  gst-launch-1.0 playbin uri=file:///home/user/video.mp4
""",
        "sim_output": SIM_OUTPUTS["file_pipeline"],
        "task": "Write the simplest possible pipeline to play /home/user/video.mp4 using the all-in-one playback element. (Remember: this element handles everything including the sink.)",
        "hint1": "There is a single element in GStreamer that does everything — source, decoder, and sink — all in one. You just give it a URI and it plays.",
        "hint2": "Use 'playbin' with the uri property. The URI must use the file:// scheme for local files. No ! linking needed since playbin is self-contained.",
        "check": lambda answer, _: "playbin" in answer and "uri=" in answer and "file://" in answer and "video.mp4" in answer,
        "answer": "gst-launch-1.0 playbin uri=file:///home/user/video.mp4",
    },

    # ── Module 3: Caps & Format Control ──
    {
        "module": "Caps & Format Control",
        "title": "What Are Caps?",
        "explanation": f"""
{colored("Caps", C.YELLOW, C.BOLD)} (capabilities) describe the format of data flowing between elements.

They are like a {colored("contract", C.BOLD)} between two elements:
  "I will send you video in THIS exact format."

A caps string looks like:
  {colored("video/x-raw,format=RGB,width=640,height=480", C.GREEN)}

Breaking it down:
  {colored("video/x-raw", C.CYAN)}     = raw (uncompressed) video
  {colored("format=RGB", C.CYAN)}      = pixel format is RGB
  {colored("width=640", C.CYAN)}       = 640 pixels wide
  {colored("height=480", C.CYAN)}      = 480 pixels tall

You insert caps into a pipeline as a {colored("caps filter", C.YELLOW)}:
  element ! {colored("video/x-raw,width=640,height=480", C.GREEN)} ! element

This forces the negotiation to use ONLY that format.
""",
        "sim_output": SIM_OUTPUTS["caps_negotiation"],
        "task": "What is the GStreamer media type string for raw (uncompressed) video? (Just type the media type)",
        "hint1": "GStreamer uses a specific string to represent uncompressed video data. It follows the pattern 'media/x-type'.",
        "hint2": "It starts with 'video/' and the 'x-raw' suffix means uncompressed/raw data.",
        "check": lambda answer, _: "video/x-raw" in answer.lower().replace(" ", ""),
        "answer": "video/x-raw",
    },
    {
        "module": "Caps & Format Control",
        "title": "Forcing Resolution",
        "explanation": f"""
By placing a {colored("caps filter", C.YELLOW, C.BOLD)} in the pipeline, you force a specific resolution.

The caps filter is just a caps string between ! operators:
  source ! {colored("video/x-raw,width=W,height=H", C.GREEN)} ! sink

This tells GStreamer: "the video MUST be this size at this point."

If the source cannot produce that size natively, you may need
{colored("videoscale", C.YELLOW)} before the caps filter to do the conversion.

Example (force 1280x720 from test source):
  videotestsrc ! video/x-raw,width=1280,height=720 ! autovideosink

Simulated negotiation:
{colored(SIM_OUTPUTS["caps_negotiation"], C.DIM)}
""",
        "sim_output": SIM_OUTPUTS["caps_negotiation"],
        "task": "Write a pipeline that generates a test pattern forced to 1280x720 resolution and displays it.",
        "hint1": "You need to insert a caps filter between the source and sink that specifies the exact width and height you want.",
        "hint2": "Put 'video/x-raw,width=1280,height=720' between videotestsrc and autovideosink, connected with ! operators.",
        "check": lambda answer, _: "videotestsrc" in answer and "width=1280" in answer and "height=720" in answer and "autovideosink" in answer and "video/x-raw" in answer,
        "answer": "gst-launch-1.0 videotestsrc ! video/x-raw,width=1280,height=720 ! autovideosink",
    },
    {
        "module": "Caps & Format Control",
        "title": "Framerate Control",
        "explanation": f"""
Framerates in GStreamer use {colored("fraction notation", C.YELLOW, C.BOLD)}: numerator/denominator.

Common framerates:
  {colored("framerate=30/1", C.GREEN)}    = 30 fps
  {colored("framerate=60/1", C.GREEN)}    = 60 fps
  {colored("framerate=24000/1001", C.GREEN)} = 23.976 fps (NTSC film)
  {colored("framerate=25/1", C.GREEN)}    = 25 fps (PAL)
  {colored("framerate=1/2", C.GREEN)}     = 0.5 fps (one frame every 2 seconds)

The fraction allows expressing exact rates without floating-point issues.
30/1 means exactly 30 frames per second. 24000/1001 is the precise NTSC
film rate (approximately 23.976 fps).

You set framerate in a caps filter just like width and height:
  videotestsrc ! video/x-raw,framerate=30/1 ! autovideosink
""",
        "sim_output": SIM_OUTPUTS["caps_negotiation"],
        "task": "Write a pipeline that generates a test pattern at exactly 60 frames per second and displays it. Use a caps filter with the framerate property.",
        "hint1": "You need a caps filter that specifies the framerate using GStreamer's fraction notation. 60 fps means 60 frames per 1 second.",
        "hint2": "Use 'video/x-raw,framerate=60/1' as your caps filter between videotestsrc and autovideosink.",
        "check": lambda answer, _: "videotestsrc" in answer and "framerate=60/1" in answer and "autovideosink" in answer and "!" in answer,
        "answer": "gst-launch-1.0 videotestsrc ! video/x-raw,framerate=60/1 ! autovideosink",
    },

    # ── Module 4: Video Filters & Effects ──
    {
        "module": "Video Filters & Effects",
        "title": "Color Space Conversion",
        "explanation": f"""
{colored("videoconvert", C.GREEN, C.BOLD)} converts between video color formats.

Different elements often expect different pixel formats:
  - Sources might output {colored("I420", C.CYAN)} (YUV planar)
  - Sinks might need {colored("BGRx", C.CYAN)} (for X11 display)
  - Encoders might want {colored("NV12", C.CYAN)} (hardware-friendly YUV)

{colored("videoconvert", C.GREEN)} is your universal translator. When in doubt,
put it between any two elements that might disagree on format.

It is so commonly needed that many pipelines include it "just in case":
  source ! {colored("videoconvert", C.GREEN)} ! sink

Think of it like a power adapter — it makes incompatible formats work together.

{colored("Pro tip:", C.BOLD)} If your pipeline fails with "not-negotiated" errors,
adding videoconvert usually fixes it.
""",
        "sim_output": SIM_OUTPUTS["basic_playing"],
        "task": "What element do you insert between two elements when they cannot agree on a video pixel format? (Just type the element name)",
        "hint1": "There is a specific GStreamer element whose sole job is to convert between different video color/pixel formats like I420, RGB, BGRx, and NV12.",
        "hint2": "The element name literally describes what it does: it converts video formats. Two words combined.",
        "check": lambda answer, _: "videoconvert" in answer.lower().replace(" ", ""),
        "answer": "videoconvert",
    },
    {
        "module": "Video Filters & Effects",
        "title": "Scaling Video",
        "explanation": f"""
{colored("videoscale", C.GREEN, C.BOLD)} resizes video frames to a different resolution.

By itself, videoscale does nothing — it needs a {colored("caps filter", C.YELLOW)}
after it to specify the target size:

  source ! {colored("videoscale", C.GREEN)} ! {colored("video/x-raw,width=320,height=240", C.YELLOW)} ! sink

The pipeline logic:
  1. Source produces video at its native resolution
  2. videoscale receives it and scales to whatever the NEXT element needs
  3. The caps filter says "I need 320x240"
  4. videoscale does the math and resizes

Without the caps filter after videoscale, it just passes video through unchanged.

Useful properties:
  {colored("method=0", C.DIM)}  Nearest neighbor (fast, blocky)
  {colored("method=1", C.DIM)}  Bilinear (good balance)
  {colored("method=2", C.DIM)}  4-tap sinc (high quality, slower)
""",
        "sim_output": SIM_OUTPUTS["basic_playing"],
        "task": "Write a pipeline that takes a test pattern, scales it down to 320x240, and displays it. You will need a scale element and a caps filter.",
        "hint1": "You need three steps after the source: scale the video, then specify the target resolution with a caps filter, then display it. The scaler needs to know what size to produce via the caps filter placed after it.",
        "hint2": "Chain: videotestsrc ! videoscale ! video/x-raw,width=320,height=240 ! autovideosink",
        "check": lambda answer, _: "videotestsrc" in answer and "videoscale" in answer and "width=320" in answer and "height=240" in answer and "autovideosink" in answer,
        "answer": "gst-launch-1.0 videotestsrc ! videoscale ! video/x-raw,width=320,height=240 ! autovideosink",
    },
    {
        "module": "Video Filters & Effects",
        "title": "Flipping & Rotating",
        "explanation": f"""
{colored("videoflip", C.GREEN, C.BOLD)} rotates or mirrors video.

The {colored("method", C.YELLOW)} property controls the transformation:

  {colored("method=clockwise", C.GREEN)}         Rotate 90 degrees clockwise
  {colored("method=rotate-180", C.GREEN)}        Rotate 180 degrees
  {colored("method=counterclockwise", C.GREEN)}  Rotate 90 degrees counter-clockwise
  {colored("method=horizontal-flip", C.GREEN)}   Mirror horizontally
  {colored("method=vertical-flip", C.GREEN)}     Mirror vertically
  {colored("method=upper-left-diagonal", C.GREEN)}  Flip along upper-left diagonal
  {colored("method=upper-right-diagonal", C.GREEN)} Flip along upper-right diagonal

Example pipeline:
  gst-launch-1.0 videotestsrc ! videoflip method=rotate-180 ! autovideosink
""",
        "sim_output": SIM_OUTPUTS["basic_playing"],
        "task": "Write a pipeline that generates a test pattern, flips it horizontally (mirror), and displays it.",
        "hint1": "You need a filter element between source and sink that can apply geometric transformations to video frames. Set its method to mirror the image left-to-right.",
        "hint2": "Use 'videoflip method=horizontal-flip' between videotestsrc and autovideosink.",
        "check": lambda answer, _: "videotestsrc" in answer and "videoflip" in answer and "horizontal-flip" in answer and "autovideosink" in answer,
        "answer": "gst-launch-1.0 videotestsrc ! videoflip method=horizontal-flip ! autovideosink",
    },
    {
        "module": "Video Filters & Effects",
        "title": "Visual Effects",
        "explanation": f"""
GStreamer includes fun {colored("visual effect", C.MAGENTA, C.BOLD)} elements:

  {colored("edgetv", C.GREEN)}     Detects edges, creates a neon outline look
  {colored("agingtv", C.GREEN)}    Simulates old film (scratches, dust, flicker)
  {colored("vertigotv", C.GREEN)}  Trippy vertigo/feedback effect
  {colored("revtv", C.GREEN)}      Reverses the video colors (waveform TV)
  {colored("quarktv", C.GREEN)}    Quantum-like random image decomposition
  {colored("dicetv", C.GREEN)}     Dices the image into randomly shifted squares

These elements are simple filters — they go between source and sink:
  videotestsrc ! {colored("agingtv", C.GREEN)} ! autovideosink

Some may need {colored("videoconvert", C.YELLOW)} before or after them
because they only accept certain pixel formats.

Tip: Chain multiple effects!
  videotestsrc ! agingtv ! edgetv ! autovideosink
""",
        "sim_output": SIM_OUTPUTS["basic_playing"],
        "task": "Write a pipeline that applies the old-film aging effect to a test pattern. Include videoconvert before the display in case of format mismatch.",
        "hint1": "You need a test source, then the aging effect filter, then a format converter as a safety measure, then the display sink. The aging element simulates old film grain and scratches.",
        "hint2": "Chain: videotestsrc ! agingtv ! videoconvert ! autovideosink",
        "check": lambda answer, _: "videotestsrc" in answer and "agingtv" in answer and "videoconvert" in answer and "autovideosink" in answer,
        "answer": "gst-launch-1.0 videotestsrc ! agingtv ! videoconvert ! autovideosink",
    },

    # ── Module 5: Encoding & Saving ──
    {
        "module": "Encoding & Saving",
        "title": "The Encoding Pipeline",
        "explanation": f"""
To save video to a file, you need a {colored("chain of elements", C.YELLOW, C.BOLD)}:

  {colored("source", C.GREEN)} ! {colored("convert", C.BLUE)} ! {colored("encoder", C.MAGENTA)} ! {colored("muxer", C.CYAN)} ! {colored("filesink", C.RED)}

What each does:
  {colored("source", C.GREEN)}    Produces raw video frames
  {colored("convert", C.BLUE)}   Converts pixel format for the encoder (videoconvert)
  {colored("encoder", C.MAGENTA)}  Compresses raw video into a codec (e.g., H.264)
  {colored("muxer", C.CYAN)}     Wraps encoded stream into a container format (e.g., MP4)
  {colored("filesink", C.RED)}  Writes bytes to a file on disk

{colored("Key concept:", C.BOLD)}
  - {colored("Codec", C.MAGENTA)} = compression algorithm (H.264, VP8, VP9, AV1)
  - {colored("Container", C.CYAN)} = file format (MP4, WebM, MKV, AVI)
  - A container holds one or more encoded streams

{colored("filesink", C.RED)} has a {colored("location", C.YELLOW)} property for the output file path.
""",
        "sim_output": SIM_OUTPUTS["encoding_pipeline"],
        "task": "In a GStreamer encoding pipeline, what element writes the final output bytes to a file on disk? (Just type the element name)",
        "hint1": "This element is the very last in an encoding pipeline. Its job is to take the muxed data and write it to a file. Think about what a 'sink' does in the context of file I/O.",
        "hint2": "The element name combines 'file' with 'sink'. It has a 'location' property for the output path.",
        "check": lambda answer, _: "filesink" in answer.lower().replace(" ", ""),
        "answer": "filesink",
    },
    {
        "module": "Encoding & Saving",
        "title": "H.264 Encoding",
        "explanation": f"""
{colored("H.264", C.MAGENTA, C.BOLD)} (also called AVC) is the most widely used video codec.

GStreamer elements for H.264:
  {colored("x264enc", C.GREEN)}   Software H.264 encoder (libx264)
  {colored("mp4mux", C.CYAN)}    Wraps H.264 into an MP4 container

Complete encoding pipeline:
  source ! videoconvert ! {colored("x264enc", C.GREEN)} ! {colored("mp4mux", C.CYAN)} ! filesink location=output.mp4

The flow:
  raw video -> convert format -> compress to H.264 -> wrap in MP4 -> save

Simulated output:
{colored(SIM_OUTPUTS["encoding_pipeline"], C.DIM)}

{colored("Note:", C.BOLD)} videoconvert is needed because x264enc expects specific
pixel formats (usually I420 or NV12), not whatever the source produces.
""",
        "sim_output": SIM_OUTPUTS["encoding_pipeline"],
        "task": "Write a complete pipeline to encode a test pattern to H.264 and save it as 'out.mp4'. Include format conversion.",
        "hint1": "You need the full encoding chain: generate test video, convert the pixel format for the encoder, compress with H.264, wrap in MP4 container, and write to disk.",
        "hint2": "Chain: videotestsrc ! videoconvert ! x264enc ! mp4mux ! filesink location=out.mp4",
        "check": lambda answer, _: "videotestsrc" in answer and "videoconvert" in answer and "x264enc" in answer and "mp4mux" in answer and "filesink" in answer and "out.mp4" in answer,
        "answer": "gst-launch-1.0 videotestsrc ! videoconvert ! x264enc ! mp4mux ! filesink location=out.mp4",
    },
    {
        "module": "Encoding & Saving",
        "title": "VP8/WebM",
        "explanation": f"""
{colored("VP8", C.MAGENTA, C.BOLD)} is a royalty-free video codec by Google, used in the {colored("WebM", C.CYAN)} container.

GStreamer elements:
  {colored("vp8enc", C.GREEN)}    VP8 encoder
  {colored("webmmux", C.CYAN)}   WebM container muxer

Pipeline:
  source ! videoconvert ! {colored("vp8enc", C.GREEN)} ! {colored("webmmux", C.CYAN)} ! filesink location=output.webm

{colored("VP8 vs H.264:", C.BOLD)}
  - VP8 is royalty-free (no patent licensing)
  - H.264 generally has better quality per bitrate
  - WebM is the standard web format (YouTube, HTML5 video)
  - MP4/H.264 has wider device support

The same pipeline structure applies — only the encoder and muxer change.
GStreamer's power is swapping elements while keeping the same architecture.
""",
        "sim_output": SIM_OUTPUTS["encoding_pipeline"],
        "task": "Write a pipeline to encode a test pattern to VP8 in a WebM container, saving as 'output.webm'. Include format conversion.",
        "hint1": "The structure is identical to the H.264 pipeline — source, convert, encode, mux, save — but you swap in the VP8 encoder and WebM muxer.",
        "hint2": "Chain: videotestsrc ! videoconvert ! vp8enc ! webmmux ! filesink location=output.webm",
        "check": lambda answer, _: "videotestsrc" in answer and "videoconvert" in answer and "vp8enc" in answer and "webmmux" in answer and "filesink" in answer and "output.webm" in answer,
        "answer": "gst-launch-1.0 videotestsrc ! videoconvert ! vp8enc ! webmmux ! filesink location=output.webm",
    },
    {
        "module": "Encoding & Saving",
        "title": "Encoding Quality",
        "explanation": f"""
Encoders have properties that control {colored("quality vs. speed vs. size", C.YELLOW, C.BOLD)}:

{colored("x264enc properties:", C.BOLD)}
  {colored("bitrate=2000", C.GREEN)}        Target bitrate in kbit/sec (higher = better quality, bigger file)
  {colored("quantizer=21", C.GREEN)}        Quality level (0-51, lower = better quality)
  {colored("speed-preset=medium", C.GREEN)} Encoding speed vs compression efficiency:
                          ultrafast, superfast, veryfast, faster, fast,
                          medium, slow, slower, veryslow, placebo
  {colored("tune=zerolatency", C.GREEN)}    Optimize for specific content type
  {colored("key-int-max=30", C.GREEN)}      Maximum frames between keyframes

{colored("Trade-offs:", C.BOLD)}
  - Higher bitrate = better quality, bigger file
  - Slower preset = better compression, slower encoding
  - Lower quantizer = better quality, bigger file

Example with quality settings:
  videotestsrc ! videoconvert ! x264enc bitrate=2000 speed-preset=slow ! mp4mux ! filesink location=hq.mp4
""",
        "sim_output": SIM_OUTPUTS["encoding_pipeline"],
        "task": "Write a pipeline to encode a test pattern to H.264 at 5000 kbit/sec bitrate using the 'slow' speed preset, saving to 'highquality.mp4'.",
        "hint1": "Start with a standard H.264 encoding pipeline and add quality-controlling properties to the encoder element. You need to set both the bitrate and the speed-preset.",
        "hint2": "Use 'x264enc bitrate=5000 speed-preset=slow' as your encoder. Chain with videoconvert before it and mp4mux + filesink after.",
        "check": lambda answer, _: "x264enc" in answer and "bitrate=5000" in answer and "speed-preset=slow" in answer and "filesink" in answer and "highquality.mp4" in answer,
        "answer": "gst-launch-1.0 videotestsrc ! videoconvert ! x264enc bitrate=5000 speed-preset=slow ! mp4mux ! filesink location=highquality.mp4",
    },

    # ── Module 6: Compositing & Overlays ──
    {
        "module": "Compositing & Overlays",
        "title": "Text Overlays",
        "explanation": f"""
{colored("textoverlay", C.GREEN, C.BOLD)} burns text onto video frames.

Key properties:
  {colored("text", C.YELLOW)}         The text string to display
  {colored("font-desc", C.YELLOW)}    Font description (Pango format): "Sans 24", "Serif Bold 36"
  {colored("valignment", C.YELLOW)}   Vertical: top, center, bottom, baseline
  {colored("halignment", C.YELLOW)}   Horizontal: left, center, right
  {colored("shaded-background", C.YELLOW)} = true adds a dark box behind text for readability

Example:
  videotestsrc ! textoverlay text="Hello World" font-desc="Sans 24" ! autovideosink

Positioning example:
  textoverlay text="Top Left" valignment=top halignment=left

{colored("Note:", C.BOLD)} textoverlay goes between source and sink, like any filter.
The text is rendered directly onto the video frames (it is NOT a separate layer).
""",
        "sim_output": SIM_OUTPUTS["basic_playing"],
        "task": "Write a pipeline that displays a test pattern with the text 'GStreamer Rocks' overlaid in Sans 32 font.",
        "hint1": "You need a text overlay filter element between your source and sink. Set its text property and font description to control what appears on screen.",
        "hint2": "Use textoverlay with text=\"GStreamer Rocks\" and font-desc=\"Sans 32\" between videotestsrc and autovideosink.",
        "check": lambda answer, _: "videotestsrc" in answer and "textoverlay" in answer and "GStreamer Rocks" in answer and "autovideosink" in answer,
        "answer": 'gst-launch-1.0 videotestsrc ! textoverlay text="GStreamer Rocks" font-desc="Sans 32" ! autovideosink',
    },
    {
        "module": "Compositing & Overlays",
        "title": "Compositing Two Streams",
        "explanation": f"""
{colored("compositor", C.GREEN, C.BOLD)} mixes multiple video streams into one output.

Unlike simple filters, compositor has {colored("multiple sink pads", C.YELLOW, C.BOLD)}:
each input stream connects to its own sink pad (sink_0, sink_1, etc.).

Basic syntax for two inputs:
  {colored("compositor name=mix", C.GREEN)} sink_0::alpha=1 sink_1::alpha=0.5 ! autovideosink \\
    videotestsrc pattern=smpte ! mix.sink_0 \\
    videotestsrc pattern=ball ! mix.sink_1

Key concepts:
  {colored("name=mix", C.YELLOW)}        Give the compositor a name to reference it
  {colored("mix.sink_0", C.CYAN)}       Connect to the first input pad
  {colored("mix.sink_1", C.CYAN)}       Connect to the second input pad
  {colored("sink_N::alpha", C.YELLOW)}  Transparency of each input (0.0 to 1.0)

Simulated output:
{colored(SIM_OUTPUTS["compositor_output"], C.DIM)}
""",
        "sim_output": SIM_OUTPUTS["compositor_output"],
        "task": "What is the name of the GStreamer element that mixes multiple video streams into a single output? (Just type the element name)",
        "hint1": "This element can accept multiple video inputs and combine them into one frame. It is used for mixing, overlaying, and picture-in-picture effects.",
        "hint2": "The element name comes from the term for combining multiple visual layers together. Think of what video editors call the process of layering footage.",
        "check": lambda answer, _: "compositor" in answer.lower(),
        "answer": "compositor",
    },
    {
        "module": "Compositing & Overlays",
        "title": "Picture-in-Picture",
        "explanation": f"""
{colored("Picture-in-Picture", C.MAGENTA, C.BOLD)} is done by positioning inputs on the compositor canvas.

Each sink pad has positioning properties:
  {colored("sink_N::xpos", C.YELLOW)}     X position (pixels from left)
  {colored("sink_N::ypos", C.YELLOW)}     Y position (pixels from top)
  {colored("sink_N::width", C.YELLOW)}    Scaled width of this input
  {colored("sink_N::height", C.YELLOW)}   Scaled height of this input
  {colored("sink_N::alpha", C.YELLOW)}    Transparency (1.0 = opaque)

Example — small ball overlay in the corner of SMPTE bars:
  compositor name=mix sink_0::xpos=0 sink_0::ypos=0
    sink_1::xpos=10 sink_1::ypos=10 sink_1::width=200 sink_1::height=150 !
    autovideosink
    videotestsrc pattern=smpte ! mix.sink_0
    videotestsrc pattern=ball ! mix.sink_1

The sink_0 stream fills the background.
The sink_1 stream is positioned at (10,10) and scaled to 200x150 pixels.
""",
        "sim_output": SIM_OUTPUTS["compositor_output"],
        "task": "In a compositor-based pipeline, what property do you set on a sink pad to control its horizontal position? Write it in the format sink_N::property (use sink_1 as the pad).",
        "hint1": "Each input to a compositor can be positioned on the output canvas. The horizontal position is measured in pixels from the left edge.",
        "hint2": "The property follows the pattern sink_N::propertyname. The property for X (horizontal) position is a short abbreviation.",
        "check": lambda answer, _: "sink_1::xpos" in answer.lower().replace(" ", ""),
        "answer": "sink_1::xpos",
    },

    # ── Module 7: Streaming ──
    {
        "module": "Streaming",
        "title": "RTP Streaming",
        "explanation": f"""
{colored("RTP", C.YELLOW, C.BOLD)} (Real-time Transport Protocol) is how video is streamed over networks.

To stream video via RTP, you need:
  1. {colored("Payloader", C.GREEN)} — Packages video frames into RTP packets
  2. {colored("UDP sink", C.CYAN)} — Sends RTP packets over the network

Common video RTP payloaders:
  {colored("rtpvrawpay", C.GREEN)}    Raw video payloader (uncompressed, high bandwidth)
  {colored("rtph264pay", C.GREEN)}    H.264 payloader (compressed, efficient)
  {colored("rtpvp8pay", C.GREEN)}     VP8 payloader

Network sinks:
  {colored("udpsink", C.CYAN)} host=IP port=PORT  — Sends UDP packets

Example (stream raw video):
  gst-launch-1.0 videotestsrc ! rtpvrawpay ! udpsink host=127.0.0.1 port=5004

Example (stream H.264):
  gst-launch-1.0 videotestsrc ! videoconvert ! x264enc tune=zerolatency !
    rtph264pay ! udpsink host=127.0.0.1 port=5004

{colored("Simulated:", C.DIM)}
{colored(SIM_OUTPUTS["rtp_streaming"], C.DIM)}
""",
        "sim_output": SIM_OUTPUTS["rtp_streaming"],
        "task": "Write a pipeline that streams a test pattern as raw video over RTP to localhost (127.0.0.1) on port 5004.",
        "hint1": "You need a test video source, then a payloader to package the raw video into RTP packets, then a UDP network sink to send those packets to a destination host and port.",
        "hint2": "Chain: videotestsrc ! rtpvrawpay ! udpsink host=127.0.0.1 port=5004",
        "check": lambda answer, _: "videotestsrc" in answer and "rtpvrawpay" in answer and "udpsink" in answer and "5004" in answer,
        "answer": "gst-launch-1.0 videotestsrc ! rtpvrawpay ! udpsink host=127.0.0.1 port=5004",
    },
    {
        "module": "Streaming",
        "title": "TCP Streaming",
        "explanation": f"""
{colored("TCP streaming", C.YELLOW, C.BOLD)} is simpler than RTP — just send raw data over TCP.

GStreamer provides:
  {colored("tcpserversink", C.GREEN)}    Starts a TCP server; clients connect to receive video
  {colored("tcpclientsrc", C.CYAN)}     Connects to a TCP server to receive video

Sender (server) pipeline:
  gst-launch-1.0 videotestsrc ! videoconvert ! x264enc tune=zerolatency !
    mpegtsmux ! tcpserversink host=0.0.0.0 port=8554

Receiver (client) pipeline:
  gst-launch-1.0 tcpclientsrc host=SERVER_IP port=8554 !
    tsdemux ! h264parse ! decodebin ! autovideosink

{colored("Key details:", C.BOLD)}
  - {colored("mpegtsmux", C.CYAN)} wraps video in MPEG-TS format (good for streaming)
  - {colored("host=0.0.0.0", C.YELLOW)} means listen on all interfaces
  - TCP is reliable (no packet loss) but adds latency vs. UDP
  - {colored("tcpserversink", C.GREEN)} waits for a client to connect before flowing data
""",
        "sim_output": SIM_OUTPUTS["rtp_streaming"],
        "task": "What GStreamer sink element starts a TCP server that clients can connect to for receiving video? (Just type the element name)",
        "hint1": "This element acts as a network server using TCP. Clients connect to it, and it sends the pipeline data to connected clients.",
        "hint2": "The element name combines 'tcp', 'server', and 'sink' — describing exactly what it does.",
        "check": lambda answer, _: "tcpserversink" in answer.lower().replace(" ", ""),
        "answer": "tcpserversink",
    },

    # ── Module 8: Real-World Pipelines ──
    {
        "module": "Real-World Pipelines",
        "title": "Transcode a File",
        "explanation": f"""
{colored("Transcoding", C.MAGENTA, C.BOLD)} = decoding one format and re-encoding to another.

Real-world scenario: Convert a video file to H.264/MP4.

Pipeline structure:
  {colored("read file", C.GREEN)} ! {colored("decode", C.YELLOW)} ! {colored("convert", C.BLUE)} ! {colored("encode", C.MAGENTA)} ! {colored("mux", C.CYAN)} ! {colored("save file", C.RED)}

Concrete elements:
  filesrc location=input.mkv ! decodebin ! videoconvert ! x264enc ! mp4mux ! filesink location=output.mp4

The flow:
  1. {colored("filesrc", C.GREEN)} reads bytes from input.mkv
  2. {colored("decodebin", C.YELLOW)} detects the codec and decodes to raw video
  3. {colored("videoconvert", C.BLUE)} adjusts pixel format for x264enc
  4. {colored("x264enc", C.MAGENTA)} encodes to H.264
  5. {colored("mp4mux", C.CYAN)} wraps in MP4 container
  6. {colored("filesink", C.RED)} writes to output.mp4
""",
        "sim_output": SIM_OUTPUTS["encoding_pipeline"],
        "task": "Write a complete transcoding pipeline: read 'input.avi', decode, convert, encode to H.264, mux to MP4, save as 'output.mp4'.",
        "hint1": "You need the full chain from reading a file to saving a new one. First read from disk and decode whatever format the input is in, then re-encode to the target format and save.",
        "hint2": "Chain: filesrc location=input.avi ! decodebin ! videoconvert ! x264enc ! mp4mux ! filesink location=output.mp4",
        "check": lambda answer, _: "filesrc" in answer and "input.avi" in answer and "decodebin" in answer and "videoconvert" in answer and "x264enc" in answer and "mp4mux" in answer and "filesink" in answer and "output.mp4" in answer,
        "answer": "gst-launch-1.0 filesrc location=input.avi ! decodebin ! videoconvert ! x264enc ! mp4mux ! filesink location=output.mp4",
    },
    {
        "module": "Real-World Pipelines",
        "title": "Resize Video",
        "explanation": f"""
{colored("Resizing", C.MAGENTA, C.BOLD)} (downscaling/upscaling) a video file.

This combines file playback, scaling, and encoding:

  filesrc ! decodebin ! videoconvert ! {colored("videoscale", C.GREEN)} !
    {colored("video/x-raw,width=640,height=360", C.YELLOW)} !
    x264enc ! mp4mux ! filesink

The key additions vs. a simple transcode:
  - {colored("videoscale", C.GREEN)} handles the actual resizing
  - {colored("caps filter", C.YELLOW)} specifies the target resolution

This is exactly how video processing tools like FFmpeg work internally —
decode, transform, re-encode.

{colored("Tip:", C.BOLD)} You can combine multiple transforms:
  decode ! videoconvert ! videoscale ! caps ! videoflip ! encode
""",
        "sim_output": SIM_OUTPUTS["encoding_pipeline"],
        "task": "Write a pipeline to read 'big_video.mp4', decode, resize to 640x360, encode to H.264, and save as 'small_video.mp4'. Include videoconvert and videoscale.",
        "hint1": "Combine file reading, decoding, format conversion, scaling with a caps filter to set the target size, then encoding and saving. The scale element needs a caps filter after it to define the target resolution.",
        "hint2": "Chain: filesrc location=big_video.mp4 ! decodebin ! videoconvert ! videoscale ! video/x-raw,width=640,height=360 ! x264enc ! mp4mux ! filesink location=small_video.mp4",
        "check": lambda answer, _: "filesrc" in answer and "big_video.mp4" in answer and "decodebin" in answer and "videoconvert" in answer and "videoscale" in answer and "width=640" in answer and "height=360" in answer and "x264enc" in answer and "filesink" in answer and "small_video.mp4" in answer,
        "answer": "gst-launch-1.0 filesrc location=big_video.mp4 ! decodebin ! videoconvert ! videoscale ! video/x-raw,width=640,height=360 ! x264enc ! mp4mux ! filesink location=small_video.mp4",
    },
    {
        "module": "Real-World Pipelines",
        "title": "Screen Recording Concept",
        "explanation": f"""
{colored("Screen capture", C.MAGENTA, C.BOLD)} on Linux uses {colored("ximagesrc", C.GREEN, C.BOLD)}.

{colored("ximagesrc", C.GREEN)} captures the X11 display (your screen) as video frames.

Basic screen recording pipeline:
  ximagesrc ! videoconvert ! x264enc ! filesink location=screen.mp4

But for a proper recording, add a muxer and tune for real-time:
  ximagesrc ! videoconvert ! x264enc tune=zerolatency speed-preset=ultrafast !
    mp4mux ! filesink location=screen.mp4

{colored("ximagesrc properties:", C.BOLD)}
  {colored("xid=0x...", C.YELLOW)}          Capture a specific window by X11 ID
  {colored("startx=100 starty=100", C.YELLOW)}  Capture region starting point
  {colored("endx=900 endy=700", C.YELLOW)}      Capture region ending point
  {colored("use-damage=false", C.YELLOW)}       Capture full frames (more reliable)

{colored("Note:", C.BOLD)} ximagesrc only works on X11 (not Wayland).
For Wayland, you would use PipeWire-based capture instead.
""",
        "sim_output": SIM_OUTPUTS["encoding_pipeline"],
        "task": "Write a pipeline to record the screen to 'recording.mp4' using H.264 encoding. Use the X11 screen capture source and include videoconvert.",
        "hint1": "The screen capture source reads pixel data from your X11 display. You need to convert the format, encode to H.264, mux into MP4, and save to a file.",
        "hint2": "Chain: ximagesrc ! videoconvert ! x264enc ! mp4mux ! filesink location=recording.mp4",
        "check": lambda answer, _: "ximagesrc" in answer and "videoconvert" in answer and "x264enc" in answer and "filesink" in answer and "recording.mp4" in answer,
        "answer": "gst-launch-1.0 ximagesrc ! videoconvert ! x264enc ! mp4mux ! filesink location=recording.mp4",
    },
]


# ─── State ────────────────────────────────────────────────────────────────────

class TutorState:
    def __init__(self):
        self.current_lesson = 0
        self.score = 0
        self.total_attempts = 0
        self.hints_used = 0
        self.lessons_passed = []


# ─── UI Helpers ───────────────────────────────────────────────────────────────

def clear_screen():
    os.system("clear" if os.name != "nt" else "cls")

def term_width():
    return shutil.get_terminal_size((80, 24)).columns

def hr(char="─", color=C.DIM):
    print(colored(char * min(term_width(), 70), color))

def print_wrapped(text, indent=0):
    width = min(term_width() - indent, 68)
    for line in text.split("\n"):
        if line.strip() == "":
            print()
        else:
            wrapped = textwrap.fill(line, width=width, subsequent_indent=" " * indent)
            print(wrapped)

def progress_bar(current, total, width=30):
    filled = int(width * current / total) if total > 0 else 0
    bar = colored("█" * filled, C.GREEN) + colored("░" * (width - filled), C.DIM)
    pct = int(100 * current / total) if total > 0 else 0
    return f"[{bar}] {pct}% ({current}/{total})"

def show_sim_output(sim_text):
    """Show simulated GStreamer output."""
    print(colored("\n  Simulated gst-launch-1.0 output:", C.CYAN, C.BOLD))
    hr("·")
    for line in sim_text.strip().split("\n"):
        print(f"    {colored(line, C.DIM)}")
    hr("·")


# ─── Main UI Screens ─────────────────────────────────────────────────────────

def show_lesson(state):
    lesson = LESSONS[state.current_lesson]
    idx = state.current_lesson
    total = len(LESSONS)

    clear_screen()

    # Header
    module_color = {
        "Pipeline Fundamentals": C.GREEN,
        "Video Sources": C.BLUE,
        "Caps & Format Control": C.YELLOW,
        "Video Filters & Effects": C.MAGENTA,
        "Encoding & Saving": C.CYAN,
        "Compositing & Overlays": C.RED,
        "Streaming": C.BLUE,
        "Real-World Pipelines": C.RED,
    }.get(lesson["module"], C.WHITE)

    mod_name = lesson['module']
    print(f"\n  {colored(f'[{mod_name}]', module_color, C.BOLD)}  Lesson {idx + 1}/{total}")
    print(f"  {colored(lesson['title'], C.WHITE, C.BOLD)}")
    print(f"  {progress_bar(len(state.lessons_passed), total)}")
    hr()

    # Explanation
    print(lesson["explanation"])
    hr()

    # Task
    print(f"\n  {colored('TASK:', C.YELLOW, C.BOLD)} {lesson['task']}")
    print()


def show_main_menu(state):
    clear_screen()
    banner()

    total = len(LESSONS)
    passed = len(state.lessons_passed)

    print(f"  {colored('Progress:', C.BOLD)} {progress_bar(passed, total)}")
    print(f"  {colored('Score:', C.BOLD)}    {state.score} points")
    if state.total_attempts > 0:
        accuracy = int(100 * passed / state.total_attempts)
        print(f"  {colored('Accuracy:', C.BOLD)}  {accuracy}%")
    print()
    hr()

    # Module overview
    modules = {}
    for i, lesson in enumerate(LESSONS):
        mod = lesson["module"]
        if mod not in modules:
            modules[mod] = []
        modules[mod].append(i)

    module_color = {
        "Pipeline Fundamentals": C.GREEN,
        "Video Sources": C.BLUE,
        "Caps & Format Control": C.YELLOW,
        "Video Filters & Effects": C.MAGENTA,
        "Encoding & Saving": C.CYAN,
        "Compositing & Overlays": C.RED,
        "Streaming": C.BLUE,
        "Real-World Pipelines": C.RED,
    }

    print(colored("\n  MODULES:\n", C.BOLD))
    for mod, indices in modules.items():
        color = module_color.get(mod, C.WHITE)
        done = sum(1 for i in indices if i in state.lessons_passed)
        status = colored(" DONE ", C.GREEN, C.BOLD) if done == len(indices) else f" {done}/{len(indices)} "
        print(f"    {colored(mod, color, C.BOLD):40s}  [{status}]")
        for i in indices:
            if i in state.lessons_passed:
                mark = colored("  [x]", C.GREEN)
            elif i == state.current_lesson:
                mark = colored("  [>]", C.YELLOW, C.BOLD)
            else:
                mark = colored("  [ ]", C.DIM)
            print(f"      {mark} {i + 1}. {LESSONS[i]['title']}")
    print()
    hr()

    print(colored("\n  COMMANDS:", C.BOLD))
    print(f"    {colored('s', C.YELLOW, C.BOLD)}tart   — Start/continue lessons from where you left off")
    print(f"    {colored('j', C.YELLOW, C.BOLD)}ump N  — Jump to lesson N")
    print(f"    {colored('c', C.YELLOW, C.BOLD)}heat   — GStreamer video cheatsheet")
    print(f"    {colored('q', C.YELLOW, C.BOLD)}uit    — Exit")
    print()


def show_cheatsheet():
    clear_screen()
    print(f"""
{colored("  GSTREAMER VIDEO CHEATSHEET", C.YELLOW, C.BOLD)}
{colored("  ═════════════════════════", C.YELLOW)}

  {colored("VIDEO SOURCE ELEMENTS:", C.BOLD)}
    videotestsrc           Test pattern generator (pattern=smpte|snow|ball|circular|...)
    filesrc                Read from file (location=/path/to/file)
    uridecodebin           Decode any URI (uri=file:///path or http://...)
    playbin                All-in-one playback (uri=..., no need for sink)
    ximagesrc              X11 screen capture (Linux)
    v4l2src                Video4Linux2 camera capture (device=/dev/video0)

  {colored("VIDEO FILTER ELEMENTS:", C.BOLD)}
    videoconvert           Color space / pixel format converter
    videoscale             Resolution scaler (needs caps filter after it)
    videoflip              Flip/rotate (method=rotate-180|horizontal-flip|clockwise|...)
    videorate              Framerate converter
    videocrop              Crop edges (top=N bottom=N left=N right=N)
    textoverlay            Burn text onto video (text="..." font-desc="Sans 24")
    compositor             Mix multiple video streams (sink_0, sink_1, ...)

  {colored("VISUAL EFFECT ELEMENTS:", C.BOLD)}
    edgetv                 Edge detection (neon outline)
    agingtv                Old film effect (scratches, dust)
    vertigotv              Vertigo/feedback effect
    revtv                  Waveform TV effect
    quarktv                Quantum image decomposition
    dicetv                 Dice the image into shifted squares

  {colored("VIDEO ENCODER ELEMENTS:", C.BOLD)}
    x264enc                H.264/AVC encoder (bitrate=N speed-preset=... tune=...)
    x265enc                H.265/HEVC encoder
    vp8enc                 VP8 encoder (for WebM)
    vp9enc                 VP9 encoder (for WebM)
    av1enc                 AV1 encoder (newest, best compression)
    jpegenc                JPEG encoder (for image sequences)
    pngenc                 PNG encoder (lossless)

  {colored("MUXER ELEMENTS:", C.BOLD)}
    mp4mux                 MP4 container (for H.264/H.265)
    webmmux                WebM container (for VP8/VP9)
    matroskamux            MKV container (for almost anything)
    mpegtsmux              MPEG Transport Stream (for streaming)
    avimux                 AVI container (legacy)

  {colored("SINK ELEMENTS:", C.BOLD)}
    autovideosink          Auto-detect best video display
    xvimagesink            X11 video display (XV extension)
    ximagesink             X11 video display (basic)
    gtksink                GTK+ window display
    filesink               Write to file (location=/path/to/output)
    udpsink                Send over UDP (host=IP port=N)
    tcpserversink          TCP server (host=IP port=N)
    fakesink               Discard data (for testing/benchmarking)

  {colored("CAPS SYNTAX:", C.BOLD)}
    video/x-raw                              Raw uncompressed video
    video/x-raw,width=1280,height=720        Force resolution
    video/x-raw,framerate=30/1               Force framerate (fraction notation)
    video/x-raw,format=I420                  Force pixel format
    video/x-raw,width=640,height=480,framerate=30/1  Combine constraints

  {colored("PIPELINE SYNTAX:", C.BOLD)}
    !                       Link operator (connects elements)
    element property=value  Set element property
    name=foo                Name an element for referencing later
    foo.                    Reference a named element
    tee name=t ! ...  t. ! ...   Split one stream into multiple

  {colored("COMMAND-LINE TOOLS:", C.BOLD)}
    gst-launch-1.0         Run a pipeline from text description
    gst-inspect-1.0        Inspect element details (pads, properties, caps)
    gst-discoverer-1.0     Analyze media file properties (codecs, resolution, etc.)

  {colored("RTP/STREAMING PAYLOADERS:", C.BOLD)}
    rtpvrawpay             Raw video RTP payloader
    rtph264pay             H.264 RTP payloader
    rtpvp8pay              VP8 RTP payloader
    rtpjpegpay             JPEG RTP payloader

  {colored("COMMON PATTERNS:", C.BOLD)}
    Test display:    gst-launch-1.0 videotestsrc ! autovideosink
    Play file:       gst-launch-1.0 playbin uri=file:///path/to/video.mp4
    Transcode:       gst-launch-1.0 filesrc location=in.mkv ! decodebin ! videoconvert ! x264enc ! mp4mux ! filesink location=out.mp4
    Resize:          gst-launch-1.0 ... ! videoscale ! video/x-raw,width=640,height=480 ! ...
    Record screen:   gst-launch-1.0 ximagesrc ! videoconvert ! x264enc ! mp4mux ! filesink location=out.mp4
""")
    input(colored("  Press Enter to return...", C.DIM))


def show_completion(state):
    clear_screen()
    total = len(LESSONS)
    score = state.score

    print(colored("""
   ╔══════════════════════════════════════════════════════════╗
   ║                                                          ║
   ║            CONGRATULATIONS!                              ║
   ║                                                          ║
   ║     You've completed all GStreamer video lessons!        ║
   ║                                                          ║
   ╚══════════════════════════════════════════════════════════╝
""", C.GREEN, C.BOLD))

    grade = "S" if score >= total * 10 else "A" if score >= total * 8 else "B" if score >= total * 5 else "C"
    grade_color = {
        "S": C.YELLOW,
        "A": C.GREEN,
        "B": C.BLUE,
        "C": C.WHITE,
    }[grade]

    print(f"  {colored('Final Score:', C.BOLD)}  {score} / {total * 10} points")
    print(f"  {colored('Grade:', C.BOLD)}        {colored(grade, grade_color, C.BOLD)}")
    print(f"  {colored('Hints Used:', C.BOLD)}   {state.hints_used}")
    print(f"  {colored('Accuracy:', C.BOLD)}     {int(100 * total / max(state.total_attempts, 1))}%")
    print()

    tips = [
        "Use GST_DEBUG=3 gst-launch-1.0 ... to see detailed debug output.",
        "gst-inspect-1.0 without arguments lists ALL available elements.",
        "The 'tee' element lets you split a stream to multiple outputs.",
        "Use fpsdisplaysink to measure actual framerate of your pipeline.",
        "GST_DEBUG_DUMP_DOT_DIR=/tmp/ generates pipeline graph .dot files.",
        "Hardware encoders (vaapih264enc, nvh264enc) are much faster than x264enc.",
        "Use queue elements between threads for parallel processing.",
    ]
    print(colored(f"  Pro tip: {random.choice(tips)}", C.CYAN))
    print()


# ─── Lesson Runner ────────────────────────────────────────────────────────────

def run_lesson(state):
    lesson = LESSONS[state.current_lesson]

    show_lesson(state)

    hint_level = 0
    attempts = 0
    while True:
        print(f"  Type {colored('hint', C.YELLOW)} for a hint, {colored('show', C.YELLOW)} to see the answer, {colored('skip', C.YELLOW)} to skip, or {colored('menu', C.YELLOW)} to go back.\n")

        try:
            cmd = input(colored("  gst> ", C.GREEN, C.BOLD)).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return "menu"

        if not cmd:
            continue

        if cmd == "menu":
            return "menu"

        if cmd == "skip":
            print(colored("\n  Skipping...", C.YELLOW))
            state.current_lesson = min(state.current_lesson + 1, len(LESSONS) - 1)
            return "next"

        if cmd == "hint":
            state.hints_used += 1
            hint_level += 1
            if hint_level == 1:
                print(f"\n  {colored('HINT (conceptual):', C.YELLOW, C.BOLD)} {colored(lesson['hint1'], C.YELLOW)}\n")
            else:
                print(f"\n  {colored('HINT (specific):', C.YELLOW, C.BOLD)} {colored(lesson['hint2'], C.YELLOW)}\n")
            continue

        if cmd == "show":
            state.hints_used += 1
            print(f"\n  {colored('ANSWER:', C.YELLOW, C.BOLD)} {colored(lesson['answer'], C.GREEN)}\n")
            continue

        if cmd in ("c", "cheat", "cheatsheet"):
            show_cheatsheet()
            show_lesson(state)
            continue

        # Check the answer
        state.total_attempts += 1
        attempts += 1

        try:
            if lesson["check"](cmd, None):
                points = max(10 - (attempts - 1) * 2, 2)
                state.score += points
                state.lessons_passed.append(state.current_lesson)

                print()
                print(colored(f"  CORRECT! +{points} points", C.GREEN, C.BOLD))

                if attempts == 1:
                    print(colored("  First try! Perfect!", C.GREEN))
                elif attempts <= 3:
                    print(colored("  Nice work!", C.GREEN))

                # Show simulated output
                if "sim_output" in lesson:
                    show_sim_output(lesson["sim_output"])

                # Show canonical answer if different
                if cmd.strip() != lesson["answer"]:
                    print(colored(f"\n  Reference solution: {lesson['answer']}", C.DIM))

                print()
                input(colored("  Press Enter to continue...", C.DIM))

                state.current_lesson += 1
                return "next"
            else:
                print(colored("\n  Not quite right. Check that your answer includes all the required elements.", C.YELLOW))
                print(colored("  Read the task carefully and try again. Type 'hint' if stuck.\n", C.DIM))
        except Exception:
            print(colored("\n  Hmm, couldn't verify. Try a different approach.\n", C.YELLOW))


# ─── Main Loop ────────────────────────────────────────────────────────────────

def main():
    state = TutorState()

    try:
        while True:
            show_main_menu(state)

            try:
                choice = input(colored("  > ", C.WHITE, C.BOLD)).strip().lower()
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if choice in ("q", "quit", "exit"):
                break

            elif choice in ("s", "start", ""):
                if state.current_lesson >= len(LESSONS):
                    show_completion(state)
                    input(colored("\n  Press Enter to return to menu...", C.DIM))
                    continue

                while state.current_lesson < len(LESSONS):
                    result = run_lesson(state)
                    if result == "menu":
                        break

                if state.current_lesson >= len(LESSONS):
                    show_completion(state)
                    input(colored("\n  Press Enter to return to menu...", C.DIM))

            elif choice.startswith(("j ", "jump ")):
                parts = choice.split()
                if len(parts) >= 2 and parts[-1].isdigit():
                    n = int(parts[-1]) - 1
                    if 0 <= n < len(LESSONS):
                        state.current_lesson = n
                        result = run_lesson(state)
                    else:
                        print(colored(f"  Lesson {n + 1} not found (1-{len(LESSONS)})", C.RED))
                        input(colored("  Press Enter...", C.DIM))

            elif choice in ("c", "cheat", "cheatsheet"):
                show_cheatsheet()

            else:
                print(colored("  Unknown command. Try: s, j N, c, or q", C.RED))
                input(colored("  Press Enter...", C.DIM))

    finally:
        print(colored("\n  Thanks for learning GStreamer! Happy pipelining.\n", C.CYAN))


if __name__ == "__main__":
    main()
