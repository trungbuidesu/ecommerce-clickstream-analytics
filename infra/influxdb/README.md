# InfluxDB (Layer 4/5 heatmap bins – minimal)

## Local

- URL: `http://localhost:8087`
- Org: `clickstream`
- Bucket: `heatmap`
- Token: `clickstream-dev-token` (demo only)

## Measurement contract (Layer 4)

```text
measurement: heatmap_bins
tags: page_type, bin_x, bin_y
field: count
```

Retention init: 7d (refine in Layer 5).
