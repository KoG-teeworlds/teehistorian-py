window.BENCHMARK_DATA = {
  "lastUpdate": 1796325983410,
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
          "id": "b71aea44434fa83f046c9578f69213b8393f38b5",
          "message": "AGENTS.md: how to build, test and change this repository (#21)",
          "timestamp": "2026-12-03T20:25:10+01:00",
          "tree_id": "43062bc4b4308fd399c149e7e424b46256227361",
          "url": "https://github.com/KoG-teeworlds/teehistorian-py/commit/b71aea44434fa83f046c9578f69213b8393f38b5"
        },
        "date": 1796325982738,
        "tool": "pytest",
        "benches": [
          {
            "name": "benchmarks/test_benchmarks.py::test_write_chunks",
            "value": 3429.3519003673828,
            "unit": "iter/sec",
            "range": "stddev: 0.000012378166270846791",
            "extra": "mean: 291.60028747498063 usec\nrounds: 3002"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_write_generator",
            "value": 3401.3034830301613,
            "unit": "iter/sec",
            "range": "stddev: 0.00004011619847283806",
            "extra": "mean: 294.00493222354794 usec\nrounds: 3364"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_synthetic_player_diffs",
            "value": 1120.686257068443,
            "unit": "iter/sec",
            "range": "stddev: 0.00003086632553691107",
            "extra": "mean: 892.3103979305134 usec\nrounds: 1063"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_file_backed_synthetic",
            "value": 1118.8566403578939,
            "unit": "iter/sec",
            "range": "stddev: 0.000016394301242313035",
            "extra": "mean: 893.7695536044058 usec\nrounds: 1082"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_create_parser_from_python_bytes",
            "value": 869172.4708036784,
            "unit": "iter/sec",
            "range": "stddev: 3.957664111143456e-7",
            "extra": "mean: 1.1505196420629293 usec\nrounds: 138122"
          },
          {
            "name": "benchmarks/test_benchmarks.py::test_parse_malformed_net_messages",
            "value": 9798.286514556201,
            "unit": "iter/sec",
            "range": "stddev: 0.000005818634370030786",
            "extra": "mean: 102.05866081935997 usec\nrounds: 8665"
          }
        ]
      }
    ]
  }
}