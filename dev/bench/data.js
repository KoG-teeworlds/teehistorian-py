window.BENCHMARK_DATA = {
  "lastUpdate": 1796736612306,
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
          "id": "113cc31398b0c14cc09661d57cf5ec1fe64d7250",
          "message": "Declare the token permissions of the workflows (#25)",
          "timestamp": "2026-12-08T14:28:05+01:00",
          "tree_id": "43154f7a3ce20825760e1f6b5da20760c403dc4c",
          "url": "https://github.com/KoG-teeworlds/teehistorian-py/commit/113cc31398b0c14cc09661d57cf5ec1fe64d7250"
        },
        "date": 1796736564779,
        "tool": "pytest",
        "benches": [
          {
            "name": "benchmarks/test_benchmarks.py::test_write_chunks",
            "value": 2755.65437273369,
            "unit": "iter/sec",
            "range": "stddev: 0.00002157597964622057",
            "extra": "mean: 362.8902121741671 usec\nrounds: 2300"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_write_generator",
            "value": 2736.22332810169,
            "unit": "iter/sec",
            "range": "stddev: 0.000017034954070516895",
            "extra": "mean: 365.4672444788233 usec\nrounds: 2581"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_synthetic_player_diffs",
            "value": 1433.9911537619514,
            "unit": "iter/sec",
            "range": "stddev: 0.000026205804866199924",
            "extra": "mean: 697.354371661629 usec\nrounds: 1348"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_file_backed_synthetic",
            "value": 1351.1460104646053,
            "unit": "iter/sec",
            "range": "stddev: 0.00003553911785667736",
            "extra": "mean: 740.1124617584001 usec\nrounds: 1399"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_create_parser_from_python_bytes",
            "value": 786516.3601435516,
            "unit": "iter/sec",
            "range": "stddev: 3.4295927737243765e-7",
            "extra": "mean: 1.2714293696541599 usec\nrounds: 170911"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_malformed_net_messages",
            "value": 9271.241195615836,
            "unit": "iter/sec",
            "range": "stddev: 0.000005133921983979882",
            "extra": "mean: 107.86042331342624 usec\nrounds: 8613"
          }
        ]
      },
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
          "id": "b2fa64301192ca916b4db0c1eecaaf5cc2cd28d3",
          "message": "Dependabot instead of the dependency-bump workflow (#26)",
          "timestamp": "2026-12-08T14:28:14+01:00",
          "tree_id": "792e192ad1ceff1e6cda8172df59377ac5f0bd51",
          "url": "https://github.com/KoG-teeworlds/teehistorian-py/commit/b2fa64301192ca916b4db0c1eecaaf5cc2cd28d3"
        },
        "date": 1796736611405,
        "tool": "pytest",
        "benches": [
          {
            "name": "benchmarks/test_benchmarks.py::test_write_chunks",
            "value": 2901.322348146427,
            "unit": "iter/sec",
            "range": "stddev: 0.000040190468546677876",
            "extra": "mean: 344.670422657059 usec\nrounds: 2657"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_write_generator",
            "value": 3357.832443377494,
            "unit": "iter/sec",
            "range": "stddev: 0.000011955915553374622",
            "extra": "mean: 297.81116743101825 usec\nrounds: 3052"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_synthetic_player_diffs",
            "value": 1338.3076497474513,
            "unit": "iter/sec",
            "range": "stddev: 0.000019487781651401403",
            "extra": "mean: 747.2123470180475 usec\nrounds: 1291"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_file_backed_synthetic",
            "value": 1298.6429500375993,
            "unit": "iter/sec",
            "range": "stddev: 0.000029993780222771663",
            "extra": "mean: 770.034596477074 usec\nrounds: 1249"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_create_parser_from_python_bytes",
            "value": 813301.8773721,
            "unit": "iter/sec",
            "range": "stddev: 4.155038219040744e-7",
            "extra": "mean: 1.2295557502352625 usec\nrounds: 112448"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_malformed_net_messages",
            "value": 9080.523329579444,
            "unit": "iter/sec",
            "range": "stddev: 0.000012109496979280102",
            "extra": "mean: 110.12581144332727 usec\nrounds: 8162"
          }
        ]
      }
    ]
  }
}