"""The story of El Niño (enso.html, elnino.js) as a video, for teachers to download (Freegrass, 26 December 2026: "we need a download button for that awesome animation").
The page is not filmed while it plays: its clock is moved one picture at a time, so the film is smooth however slow the machine is. Workflow "Film of El Niño (by hand)": one machine a chapter.
  python tools/film/elnino.py chapter <0-7> <out.mp4>    one chapter, from the website that is served on localhost:8140
  python tools/film/elnino.py join <folder> <out.mp4>    title, the chapters and the credits, one flowing into the other"""
import glob
import subprocess
import sys

from playwright.sync_api import sync_playwright

W, H, FPS = 1920, 1080, 30
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--force-color-profile=srgb"]
CLOCK = """localStorage.setItem('asif-units', 'metric'); window.filmClock = () => { let now = performance.now(), wait = []; const own = new WeakMap(); window.requestAnimationFrame = f => wait.push(f);
  window.filmStep = ms => { now += ms; const q = wait; wait = []; q.forEach(f => f(now)); for (const a of document.getAnimations()) { a.pause(); const t = (own.has(a) ? own.get(a) : 0) + ms; own.set(a, t); a.currentTime = Math.min(t, a.effect.getComputedTiming().endTime); } }; };"""
CARD = """<style>body{margin:0;width:1920px;height:1080px;display:flex;flex-direction:column;justify-content:center;align-items:center;background:radial-gradient(120%% 90%% at 50%% 20%%,#17415f,#0a1b2b 70%%);color:#eef5f9;font-family:Inter,system-ui,sans-serif;text-align:center}
 h1{font-size:118px;letter-spacing:-.03em;margin:0 0 26px;font-weight:700}p{font-size:42px;margin:0 0 14px;color:#bcd3e0;max-width:1500px;line-height:1.45}small{font-size:30px;color:#8fb0c4;line-height:1.6;margin-top:54px;max-width:1500px}</style>%s"""
TITLE = "<h1>The story of El Niño</h1><p>How the largest ocean on Earth tipped over, in 1997 and today</p><p style='margin-top:46px;color:#fff'>A film by FreeGrass</p><small style='margin-top:20px'>asif-charts.github.io</small>"
END = "<h1>Thank you for watching</h1><p>See it move, and look at the newest numbers:<br>asif-charts.github.io/enso.html</p><small>Nothing is made up: the sea is from NOAA GODAS, the rain from NOAA CMAP, the land and the sea floor from NOAA ETOPO.<br>The cyclones are from NOAA IBTrACS. Teachers can show this film as often as they like.<br>Made with the help of AI, for the Arctic Sea Ice Forum.</small>"


def writer(out):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS), out], stdin=subprocess.PIPE)


def chapter(n, out, most=0):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS); g = b.new_page(viewport={"width": W, "height": H}); bad = []; g.on("pageerror", lambda e: bad.append(str(e))); g.add_init_script(CLOCK)
        g.goto("http://localhost:8140/enso.html"); g.evaluate("document.querySelector('.en-stage').scrollIntoView({block:'center'})"); g.wait_for_function("!!window.asifNino", timeout=120000)
        g.add_style_tag(content=".en-stage .en-play{visibility:hidden} .to-top,.back-top,#top,.us-ask{display:none!important}"); g.wait_for_timeout(20000)      # the newest El Niño is loaded a little later
        g.evaluate("filmClock(); document.querySelector('.en-stage').classList.add('en-big'); document.documentElement.classList.add('at-still')"); g.wait_for_timeout(1500)
        if n:                                                                                        # the camera and the air come from the end of the chapter before
            g.evaluate(f"asifNino.tell({n - 1}, 0); asifNino.run(true)"); [g.evaluate("filmStep(80)") for _ in range(30)]
            last = g.evaluate(f"(() => {{ let l = 0; for (let q = 1; q < 20; q++) {{ try {{ asifNino.tell({n - 1}, q); l = q; }} catch (e) {{ break; }} }} return l; }})()"); g.evaluate(f"asifNino.tell({n - 1}, {last})"); [g.evaluate("filmStep(80)") for _ in range(70)]
        g.evaluate(f"asifNino.tell({n}, 0); asifNino.run(true)"); f, k = writer(out), 0
        while True:
            g.evaluate(f"filmStep({1000 / FPS})")
            if g.evaluate("asifNino.state()[0]") != n or (most and k >= most): break
            f.stdin.write(g.screenshot(type="jpeg", quality=95)); k += 1
            if k % 300 == 0: print(k, g.evaluate("asifNino.state()")[:3], flush=True)
        f.stdin.close(); f.wait(); print(f"chapter {n}: {k} pictures, {k / FPS:.0f} seconds, errors {bad}"); assert not bad and k > 30
        b.close()


def join(folder, out):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS); g = b.new_page(viewport={"width": W, "height": H})
        for name, text, s in (("00title", TITLE, 5), ("99end", END, 9)):
            g.set_content(CARD % text); g.wait_for_timeout(500); g.screenshot(path=f"{folder}/{name}.png"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", str(s), "-r", str(FPS), "-i", f"{folder}/{name}.png", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", f"{folder}/{name}.mp4"], check=True)
        b.close()
    parts = sorted(glob.glob(f"{folder}/*.mp4")); length = [float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", x], capture_output=True, text=True).stdout) for x in parts]; print(parts, length)
    steps, at, was = [], 0, "[0:v]"
    for i in range(1, len(parts)): at += length[i - 1] - .5; steps.append(f"{was}[{i}:v]xfade=transition=fade:duration=0.5:offset={at:.3f}[v{i}]"); was = f"[v{i}]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *sum((["-i", x] for x in parts), []), "-filter_complex", ";".join(steps), "-map", was, "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-metadata", "title=The story of El Niño", "-metadata", "comment=asif-charts.github.io", out], check=True)


if __name__ == "__main__":
    if sys.argv[1] == "chapter": chapter(int(sys.argv[2]), sys.argv[3], int((sys.argv + [0])[4]) if len(sys.argv) > 4 else 0)
    else: join(*sys.argv[2:4])
