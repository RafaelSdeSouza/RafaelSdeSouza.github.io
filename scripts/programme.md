# Reproducing the Research Programme

The programme contains only published work, public preprints, and the explicitly labelled synthetic teaching example. The editorial source is `content/programme.json`. The generated page, topic anchors and publication filters share the same records.

## GDS 4608

Use `node scripts/programme_plates.cjs` with Node 22 or later after regenerating `assets/paths/gzmerger29.json` with `scripts/prepare_paths.py`. This optional step uses the site's copy of D3, with no network traffic. The generated plates are checked in so the Python-only build still works. The observation, centre assignments, support and coordinates are from the public reproduction of [RadialPaths, Fig. 5](https://arxiv.org/abs/2608.26326), JADES DR2 GZMERGER29.

The single-band F277W map uses a fixed asinh stretch and false colour. Zero and negative intensities share a display floor. Data are plotted with y increasing upwards. The native pitch is about 0.030 arcsec per pixel. The centres at (221,72) and (133,129) are marked at pixel centres. The equal-radius lines are drawn within each centre's own grid mask, excluding artificial closures at the mask boundary. Both sets use a spacing of 0.1 and a highlighted middle contour. The plots show 30 bins of median intensity per centre, normalised to the peak over the whole footprint, on the same log scale. The linked explorer supplies the original pixel readings and 16th to 84th percentiles.

## Deuterium

The nuclear entry contains the 20 rows at 0.10–1.00 GK of [Moscoso et al. (2021), Table 4](https://arxiv.org/pdf/2109.00049#page=14). An SVG and a plain table are rendered from those same rows. The controls select temperature by row and by nearest horizontal position. The factor uncertainty is multiplicative.

## Figures

The MaNGA velocity panel is the public spectropath preprint's Figure 8. The JADES segmentation mosaic is from the public SAGUI project and is distinct from its comparison figures 8 and 9. CAPIVARA Figure 2, SCONCE Figure 5, Kuhn et al. Figure 3, and the supernova network use the archive assets unmodified. Paper references and project links are maintained in the topic records. Run `make update` to validate and rebuild.

