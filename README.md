# yjgong510.github.io

Personal research homepage of Young Jin Gong, based on [Jon Barron's website template](https://github.com/jonbarron/jonbarron_website).

## Structure

- `index.html` – all page content (papers, projects, patents, talks)
- `stylesheet.css` – layout and light/dark colors
- `images/` – still thumbnails (CAD renderings, figures)
- `videos/` – short looping thumbnail videos (H.264, 640×480, no audio). Clips are cropped to 4:3 from the original footage, never stretched or letterboxed.

## Editing notes

- Each paper or project is one `<div class="item">` block. Add `hl` to the class for a highlighted (first-author) row.
- A thumbnail with `data-video` shows the image by default and plays the video on hover (autoplays on touch devices).
- Blocks with `class="is-hidden"` are built but not shown (the GitHub link in the header). Remove that class to show them.
- The repository is private for now; GitHub Pages serves a private repo only on paid plans, so make it public (or upgrade) when the site is ready to go live.

## Rebuilding the media

The thumbnails and videos are built by the scripts in `tools/` from the original footage, logs and papers, which are not in this repository.

- `tools/paths.py` sets where inputs are read from; override with environment variables:
  `PHD_ROOT` (folder with the original footage, logs and papers), `HOMEPAGE_WORK` (intermediate data extracted from them), `FONT_DIR` (folder with `arial.ttf` and `arialbd.ttf`).
- `python tools/unpack_sources.py` re-extracts the intermediates that come straight out of a .pptx or .zip.
- Each script's docstring gives its usage, sources and synchronization constants. Write outputs to a scratch folder first, check them, then copy them into `images/` and `videos/`.
- Requirements: Python 3 with numpy, Pillow, openpyxl, pycairo and lxml; ffmpeg and ffprobe on the PATH.
  Pillow must have raqm text layout (`PIL.features.check('raqm')` is True), or labels come out about 2% narrower and wrap differently. On Windows that means a FriBiDi DLL (`fribidi-0.dll`) next to `python.exe` or on the PATH.
- CV: `cd cv && xelatex cv.tex`, then copy `cv/cv.pdf` to `cv.pdf`. The Inter fonts used by the CV are in `cv/fonts/` (SIL Open Font License).
