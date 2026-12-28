# The film of the page

The scene at the top of the [project page](https://hudsonbrendon.github.io/gba-link/) is a film of 381
frames that moves with the scroll. There are two: the black case, for the light theme, and the white one,
for the dark theme. The frames are not in the repository. They are in `film.tar.gz`, in the release
`site-film`, and `.github/workflows/pages.yml` puts them in `docs/film/` when it publishes the page.

| | |
| --- | --- |
| `film.py` | this project's scene: what is in it, where it goes, and the chapters |
| `kit.py` | what the four Link projects share: materials, shapes, the Link and its case, lights, camera, rendering |
| `encode.sh` | the frames, from PNG to the two sizes of WebP the page loads |

To make it again (Blender 5.2 and `cwebp`; three passes: the film, the layers of the opening and the picture at the foot of the page):

```sh
for c in black white; do
  CASE=$c blender -b --factory-startup -P film/film.py -- frames 0-380 out/$c 1280 48
  CASE=$c blender -b --factory-startup -P film/film.py -- hero out/$c 1280 48
  CASE=$c blender -b --factory-startup -P film/film.py -- closing out/$c/closing.png
  bash film/encode.sh out/$c docs/film/$c
done
tar czf film.tar.gz -C docs film
```

`film.py` also writes `docs/film.json`: the chapters, and where the console's screen and the phone are in each frame. The
page puts real HTML in those places, so what they show can change without rendering anything.

The icons in `icons/` are from [Lucide](https://lucide.dev) (ISC licence).
