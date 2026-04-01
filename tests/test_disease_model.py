import os
import sys
import asyncio
import io

os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
os.environ["TF_USE_LEGACY_KERAS"] = "1"

backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

from services.disease_service import disease_service

print(f"Model loaded: {disease_service.model is not None}")
if disease_service.model:
    print(f"Input shape:  {disease_service.model.input_shape}")
    print(f"Output shape: {disease_service.model.output_shape}")
    print(f"Classes count: {disease_service.model.output_shape[-1]}")
    print("\n✅ Disease detection service is ready to use!")
else:
    print("❌ Model not loaded — check ml_models/Model.hdf5")
