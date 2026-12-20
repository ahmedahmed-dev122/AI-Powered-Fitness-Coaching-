from pathlib import Path
from urllib.request import urlretrieve
root=Path("inputs")
root.mkdir(exist_ok=True)
urlretrieve("https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task",root/"model.task")
for i in range(1,11):
 urlretrieve(f"https://www.kaggle.com/api/v1/datasets/download/hasyimabdillah/workoutfitness-video/push-up%2Fpush-up_{i}.mp4",root/f"{i}.mp4")
