window.BENCHMARK_DATA = {
  "lastUpdate": 1797080355823,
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
          "id": "957a5b5fe316fa717cd618463009fa54d46cf788",
          "message": "Update serde_json to 1.0.157 (RUSTSEC-2026-0659) (#27)",
          "timestamp": "2026-12-12T13:58:12+01:00",
          "tree_id": "8b30b0beac015a672dcbf7008430e14c5797c154",
          "url": "https://github.com/KoG-teeworlds/teehistorian-py/commit/957a5b5fe316fa717cd618463009fa54d46cf788"
        },
        "date": 1797080355115,
        "tool": "pytest",
        "benches": [
          {
            "name": "benchmarks/test_benchmarks.py::test_write_chunks",
            "value": 5358.20358446963,
            "unit": "iter/sec",
            "range": "stddev: 0.000009466179631922744",
            "extra": "mean: 186.62971352906945 usec\nrounds: 4154"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_write_generator",
            "value": 5676.40992254018,
            "unit": "iter/sec",
            "range": "stddev: 0.000007266520924791538",
            "extra": "mean: 176.1676858517826 usec\nrounds: 5195"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_synthetic_player_diffs",
            "value": 1696.2721177336782,
            "unit": "iter/sec",
            "range": "stddev: 0.000014715964960490941",
            "extra": "mean: 589.5280536333171 usec\nrounds: 1734"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_file_backed_synthetic",
            "value": 1631.0147465106281,
            "unit": "iter/sec",
            "range": "stddev: 0.000011870920341132765",
            "extra": "mean: 613.1152413792623 usec\nrounds: 1363"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_create_parser_from_python_bytes",
            "value": 1263432.010158381,
            "unit": "iter/sec",
            "range": "stddev: 2.0873022260617505e-7",
            "extra": "mean: 791.494905906842 nsec\nrounds: 145561"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_malformed_net_messages",
            "value": 13964.339228138479,
            "unit": "iter/sec",
            "range": "stddev: 0.000015660189438290334",
            "extra": "mean: 71.61097876976348 usec\nrounds: 12859"
          }
        ]
      }
    ]
  }
}