# NASA LM1021 input data

The five files in `raw/` were downloaded directly from NASA on 2026-12-08. The workshop web page supplies context and advises hydrostatic pressure interpolation for propagation. The Phase 0 loader reads the pressure lookup tables as delivered. [NASA workshop documentation](https://lbpw.larc.nasa.gov/sbpw2/propagation/)

| Original file | Bytes | SHA-256 |
| --- | ---: | --- |
| [README](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/README) | 4147 | `ba3604e86fe891cda03d8b352049a980bae9697e04b22bd6ac111a7e75e53fea` |
| [lm1021_dpp.plt](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/near-field/lm1021_dpp.plt) | 78810 | `befda3fe06d990415a8269f5664db6c226ce626fae6a47ab0da3aa0347449a9d` |
| [atmospheric_profile_1.txt](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/atmospheric_profiles/atmospheric_profile_1.txt) | 792 | `9bb875793f61e4311827fe91dea9320930698f0f222004d3df79b689a85da5bf` |
| [atmospheric_profile_2.txt](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/atmospheric_profiles/atmospheric_profile_2.txt) | 788 | `8c87d7ae61520c387873fb7479f10b2ad225e25f37ab49a40852a5f04ddbd6ec` |
| [standard_atmo.txt](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/atmospheric_profiles/standard_atmo.txt) | 1238 | `3b6a4de1c042be32b7a5727cc2c3e936ea1b829dd5a6f663f9473715ce06e78d` |

The downloaded README confirms the LM1021 aircraft concept, Mach 1.6, 16,764 m cruise altitude, 222.59 m propagation starting distance R, R/L = 3.1299 and a ground reflection factor of 1.9. It gives −90° through +90° in 10° increments and identifies 0° as under-track. The two columns are X in meters and dimensionless dp/p. The dataset comes from a near-field CFD cylinder, with no experimentally measured ground-level pressure waveform in this archive.

The Tecplot file has a title, two variable names and one `Azimuth` zone for each roll angle. The realistic atmosphere files contain one table each with altitude (m), temperature (K), X-Wind and Y-Wind (m/s), RH (%) and pressure (Pa). Wind components point toward east and north, respectively. The standard atmosphere declares no winds and supplies separate altitude tables for temperature and pressure and for RH. Ground altitude in the workshop cases is the lowest altitude in the corresponding profile.

The loaders read ASCII, ignore blank lines and surrounding whitespace, and tokenize numeric rows on whitespace, including the scientific notation present in profile 2. They preserve source row order, all parsed values and the separate altitude grids. Unrecognized headers and malformed rows raise errors. Validation checks duplicates, ordering and finite values.

The NASA case directory states that its hosted files are in the public domain. Preserve their attribution and provenance with this project. [NASA case directory notice](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/)

If local copies are missing, download each linked file directly into `data/raw/` with the filename shown above. Use the browser’s Save Link As action or `curl.exe --fail --location --output data/raw/<filename> <URL>` with the corresponding URL. Preserve the downloaded bytes and run the validator to confirm them. Git is configured to preserve raw file line endings.
