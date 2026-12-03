# Banswara pilot: water bodies, forest and commons

Built on 2 December 2026. Everything here is for Banswara district, Rajasthan, on its 2011 boundary.

## What the data says

Water. Satellites show 513 water bodies. Of these, 455 are tanks, 57 are river stretches and one is the Mahi Bajaj Sagar reservoir. The record runs for 1972, 1975, 1976, 1980 and 1987, then every year for 1989 to 2021.

The 178 larger tanks (5 ha or more) covered about 3,197 ha in the wet years 1975-76. The likely range is 2,846 to 3,664 ha. The same tanks covered 3,364 ha in 1994/96 and 3,372 ha in 2013/19. The total has held for fifty years.

Single tanks have moved a lot. 24 lost half or more of their spread since 1975-76. 38 appeared between 1977 and 1994. 22 more are new since the mid-1990s.

Lodha tank covered about 9 ha in 1975-76 (range 7 to 11), about 10 ha in 1994/96 and about 15.5 ha in 2013/19.

Forest. Four sources give four answers. Forest Survey of India counts 26,861 ha of forest cover in 2021. The GLC_FCS30D land cover maps count about 108,000 ha. Land records class 93,253 ha as forest in 2011. The Hansen global map sees under 500 ha, since open teak forest fails its canopy rule. Treat any single forest trend with care.

Commons. Land records show pasture at 7.6 per cent of the district in 1960-61, 5.8 per cent in 1988-89 and 2.6 per cent in 2011. Barren land fell from 31 per cent to 7 per cent. Net sown land rose from 33 per cent to 49 per cent. Land classed as forest rose from 5 per cent to about 21 per cent.

## Files

`data/water_bodies.csv` has one row per water body. The `label` column is the name. Correct it by hand where you know the local name.

`data/water_body_year.csv` has the yearly area for each water body. `max_water_ha` is the largest spread seen that year. `oct_nov_ha` and `summer_ha` are seasonal readings. `low_ha` and `high_ha` give the range for the older sensor.

`data/water_bodies_outlines.geojson` has the outline of each water body. Open it in QGIS or geojson.io.

`data/district_year.csv` has district totals by year, with rainfall and land cover.

`data/villages.csv` and `data/village_year.csv` have 1,095 villages, with Census 2011 land records and population, and yearly land cover and water.

`data/land_records.csv` and `data/land_records_village_directory_series.csv` have the district land-record shares for 1960-61 to 2011.

`data/forest_measures.csv` has the forest figures side by side.

`scripts/` has the Python code that made every number. Run order: get_water, get_monthly, build_stack, bodies, get_mss, mss_prep, water_final, calib, names, forest, glc, villages, build_out.


## How it was made

Water for 1989 to 2021 comes from the JRC Global Surface Water maps (30 m Landsat). Water for 1972 to 1987 was mapped here from Landsat MSS scenes (60 m). The 60 m method was tested by blurring a 1996 Landsat image. It came within 5 to 10 per cent of the 30 m map.

Wet-year size is the larger of two wet years in each period: 1975 and 1976, 1994 and 1996, 2013 and 2019.

Land cover is from GLC_FCS30D (Zenodo record 15063683). Rainfall is CHIRPS v3. Village outlines are from the DataMeet village boundaries project. Land records come from the District Census Handbooks of 1961, 1971 and 1991, the 1974 Rajasthan District Gazetteer and the Census 2001 and 2011 Village Directories.

## Where it is weak

No Landsat images exist for Banswara for 1984 to 1988.

Satellites see open water only. A tank under lotus or water hyacinth reads smaller than it is.

Tanks under 5 ha are too small for the 1970s sensor.

Only 24 water bodies carry a checked name. The rest are named by village.

Land records before 2001 include Peepalkhoont tehsil, which left the district in 2008. Compare shares and not hectares.

The rise in forest in the land cover maps after 2004 has no second source yet.

## Not done

Revenue of the land and forest departments by district. No open source carries it. The likely sources are the Forest Department's Banswara division annual reports, the district statistical outline and CAG audit reports. An RTI request may be the fastest path.

Land use statistics for years after 2011. The national portal did not open from here.

Tanks that vanished fully before 1989. The method follows water bodies that exist in the later record.
