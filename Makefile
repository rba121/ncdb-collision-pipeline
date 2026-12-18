YEARS = 2019 2020 2021
ingest:   ; python ingestion/download_ncdb.py --year 2019 --local-file data/incoming/ncdb_2019.csv; \
            python ingestion/download_ncdb.py --year 2020 --local-file data/incoming/ncdb_2020.csv; \
            python ingestion/download_ncdb.py --year 2021 --local-file data/incoming/ncdb_2021.csv
run:      ; python -m pipeline.run_year --year 2019; python -m pipeline.run_year --year 2020; \
            python -m pipeline.run_year --year 2021 --rename-by-position   # 2021 file has French headers
check:    ; for y in $(YEARS); do python quality/checks.py $$y; done
test:     ; PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest
results:  ; python scripts/analyze_results.py $(YEARS)
