## Homepage gallery

The seven research illustrations share a Blender camera and a consistent colour palette. See [the scientific inputs and rendering notes](../../../scripts/gallery.md) and [the public gallery](../../../gallery.html). The stars, illumination and relief are visual choices. Public observations, simulations, figures and model sample sizes supply each scene's scientific structure. Run sh scripts/make_gallery.sh to reproduce the artwork.

## NGC 628, the Phantom Galaxy

The Webb and Hubble views are from [NASA SVS release 31290](https://svs.gsfc.nasa.gov/31290/). The full frame from each telescope was converted to WebP at the same display resolution. The comparison shows the same field in both images. These are published colour composites and illustrate a change of wavelength. They are not a quantitative comparison of flux, a CAPIVARA result or an observation credited to the author of this site.

NASA, ESA, CSA, STScI, PHANGS Team, Janice Lee (STScI), Thomas Williams (Oxford).

- Webb — STScI-01HM9SJJYK57J82GWPYVV2292X-webb.png
- Hubble — STScI-01HM9SNG8DJTA2YNFZW6PFZG4H-hst.png

The other four SVGs are conceptual scientific illustrations. Regenerate with `node scripts/draw_programme.mjs`.

## RadialPaths

The two Blender plates show a synthetic footprint. Both use the same mask, camera, altitude scale and contour intervals. The second centre is the only change. For each pixel, c is the shortest distance inside the mask to a supplied centre and b is the distance to the boundary. The surface height is proportional to b/(b+c), or 1 − ρ_D. Colour denotes the nearest centre. The graphic represents a radial coordinate, not a three-dimensional reconstruction of a galaxy or a flux measurement.

The code reproduces the eight-neighbour distance calculation of [RadialPaths](https://github.com/RafaelSdeSouza/radialpaths/blob/main/src/radialpaths/geometry.py) using SciPy. Run `sh scripts/make_plates.sh` from the source folder with NumPy, SciPy, contourpy, Blender 4.3 and ImageMagick.
