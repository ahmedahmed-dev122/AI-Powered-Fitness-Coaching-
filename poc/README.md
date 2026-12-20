# FORMORA push-up prototype

Run with Python 3.12 and PostgreSQL 17 in an isolated development database. Use a role with permission to create tables. The prototype creates formora_trial and appends ten rows per successful run. It starts a temporary FastAPI server on loopback. It has no authentication or mobile UI.

1. In a new virtual environment run python -m pip install -r requirements.txt
2. Run python fetch.py to download ten public clips and the model to inputs. Source https://www.kaggle.com/datasets/hasyimabdillah/workoutfitness-video
3. Set FORMORA_DSN to a local PostgreSQL connection string. For example in PowerShell use $env:FORMORA_DSN='host=127.0.0.1 dbname=formora user=your_user' with credentials in pgpass.
4. Run python trial.py inputs from the extracted folder. The script writes measurements.csv and requests.json to the current directory. The original evidence is under evidence/.

## Interpretation

Each 150-frame clip stands in for one set. Clips 1–9 are side views and 10 is frontal. Visual estimates use sampled frames plus boundary checks, with incomplete cycles excluded. These are provisional labels. The counter tracks the left elbow from extension above 150 degrees through flexion below 105 degrees and back to extension. Detection requires 33 landmarks, without testing their position accuracy.

Throughput includes decoding, pose inference and counting. It excludes opening the video, initializing the model, rendering and saving. Aggregate FPS divides total frames by total timed seconds. Laptop replay cannot establish camera performance on a phone.

The client opens a new local HTTP connection for each POST. Timing ends after reading the response. FastAPI commits the insert before responding. The script checks every response, matches the logged body to the sent JSON and reads back all rows. The audit covers the ten /sets bodies only. It does not inspect unrelated network traffic. No RLS, production deployment or mobile security claim is tested.
