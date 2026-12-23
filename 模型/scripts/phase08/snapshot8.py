from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey8 import *
assert sha(B.filepath)==SEED
snapshot()