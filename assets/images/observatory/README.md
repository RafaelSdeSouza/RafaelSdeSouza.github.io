## Homepage gallery

All four slides are original, illustrative Blender scenes. They contain no survey pixels. Their captions link to the corresponding research. Run `sh scripts/make_gallery.sh` in the source directory to regenerate the 2256 by 1410 WebP files. The scripts use Blender 4.3 with NumPy and SciPy, a Python environment with NumPy, SciPy and contourpy, and ImageMagick. The camera projects the meshes onto a linear intensity buffer. Cycles renders the curve pass in the spectral and radial illustrations.

- SAGUI uses a synthetic stellar disc, spiral associations and dust extinction. The segmentation mosaic in the paper section shows the research results.
- RadialPaths uses the two-centre relative depth surface below. The luminous particles are an illustration of the shape of the coordinate surface.
- spectropath uses an illustrative sequence of two-component Gaussian line profiles. The traces vary in relative peak intensity and separation.
- SCONCE uses an idealised filament network constructed from a three-dimensional Voronoi diagram. The DES weak-lensing map in Research comes from a separate study.

## NGC 628, the Phantom Galaxy

The Webb and Hubble views are from [NASA SVS release 31290](https://svs.gsfc.nasa.gov/31290/). The full frame from each telescope was converted to WebP at the same display resolution. The comparison shows the same field in both images. These are published colour composites and illustrate a change of wavelength. They are not a quantitative comparison of flux, a CAPIVARA result or an observation credited to the author of this site.

NASA, ESA, CSA, STScI, PHANGS Team, Janice Lee (STScI), Thomas Williams (Oxford).

- Webb — STScI-01HM9SJJYK57J82GWPYVV2292X-webb.png
- Hubble — STScI-01HM9SNG8DJTA2YNFZW6PFZG4H-hst.png

The other four SVGs are conceptual scientific illustrations. Regenerate with `node scripts/draw_programme.mjs`.

## RadialPaths

The two Blender plates show a synthetic footprint. Both use the same mask, camera, altitude scale and contour intervals. The second centre is the only change. For each pixel, c is the shortest distance inside the mask to a supplied centre and b is the distance to the boundary. The surface height is proportional to b/(b+c), or 1 − ρ_D. Colour denotes the nearest centre. The graphic represents a radial coordinate, not a three-dimensional reconstruction of a galaxy or a flux measurement.

The code reproduces the eight-neighbour distance calculation of [RadialPaths](https://github.com/RafaelSdeSouza/radialpaths/blob/main/src/radialpaths/geometry.py) using SciPy. Run `sh scripts/make_plates.sh` from the source folder with NumPy, SciPy, contourpy, Blender 4.3 and ImageMagick.
