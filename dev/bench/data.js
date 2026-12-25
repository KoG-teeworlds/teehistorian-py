window.BENCHMARK_DATA = {
  "lastUpdate": 1798212099236,
  "repoUrl": "https://github.com/KoG-teeworlds/teehistorian-py",
  "entries": {
    "Benchmark": [
      {
        "commit": {
          "author": {
            "email": "avolicious@kog.tw",
            "name": "Avolicious",
            "username": "Avolicious"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "795b80b2f3b90824d0ab766f9e6d7ce92315508a",
          "message": "Reject unsafe map names when saving downloaded maps (#40)",
          "timestamp": "2026-12-25T16:20:28+01:00",
          "tree_id": "d03537a04a43236a2e29c4bcc3ecdfdb82085c77",
          "url": "https://github.com/KoG-teeworlds/teehistorian-py/commit/795b80b2f3b90824d0ab766f9e6d7ce92315508a"
        },
        "date": 1798212098105,
        "tool": "pytest",
        "benches": [
          {
            "name": "benchmarks/test_benchmarks.py::test_write_chunks",
            "value": 3853.8620036957004,
            "unit": "iter/sec",
            "range": "stddev: 0.00001106184069566562",
            "extra": "mean: 259.47997075168746 usec\nrounds: 3419"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_write_generator",
            "value": 4178.817141322649,
            "unit": "iter/sec",
            "range": "stddev: 0.000012249078581513306",
            "extra": "mean: 239.30216761853507 usec\nrounds: 4027"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_synthetic_player_diffs",
            "value": 1711.9020438348696,
            "unit": "iter/sec",
            "range": "stddev: 0.000024348808768158752",
            "extra": "mean: 584.1455728155321 usec\nrounds: 1648"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_file_backed_synthetic",
            "value": 1710.1451394449552,
            "unit": "iter/sec",
            "range": "stddev: 0.000023131161241837057",
            "extra": "mean: 584.7456902544307 usec\nrounds: 1611"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_create_parser_from_python_bytes",
            "value": 1026611.3737870405,
            "unit": "iter/sec",
            "range": "stddev: 2.856441701462621e-7",
            "extra": "mean: 974.0784346769173 nsec\nrounds: 183554"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_malformed_net_messages",
            "value": 11374.622769623607,
            "unit": "iter/sec",
            "range": "stddev: 0.000008521733529922833",
            "extra": "mean: 87.91500344701899 usec\nrounds: 10734"
          }
        ]
      }
    ]
  }
}