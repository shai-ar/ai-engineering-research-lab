# Capacity study: high-volume usage ingestion

Scenario assumptions: 3,200 events/s average, 14 KB/event, 259 days retention, three replicas. Decimal units. 276,480,000 events/day; 3.87072 TB/day; 1,002.51648 TB retained raw; 3,007.54944 TB replicated. Excludes compression, indexes, backups and overhead. These are arithmetic estimates, not benchmarks.

Design alternatives: partitioned durable event log, object storage with columnar compaction, hot analytical projections and cold retention tiers. Partition by tenant plus shard where skew demands it. Measure peak throughput, consumer lag, compaction cost, recovery time and query latency. Avoid retaining three full hot copies for the entire retention period without cost and compliance analysis.
