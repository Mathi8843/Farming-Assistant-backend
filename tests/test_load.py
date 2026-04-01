import os
import sys
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
os.environ["TF_USE_LEGACY_KERAS"] = "1"

backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

try:
    import tf_keras as keras
    print("Using tf_keras (Keras 2 compat)")
except ImportError:
    import tensorflow as tf
    keras = tf.keras
    print("Using tf.keras")

model_path = os.path.join(backend_dir, 'ml_models', 'Model.hdf5')
print("Model path:", model_path)
print("Exists:", os.path.exists(model_path))

try:
    model = keras.models.load_model(model_path, compile=False)
    print("SUCCESS: Model loaded!")
    print("Input shape:", model.input_shape)
    print("Output shape:", model.output_shape)
except Exception as e:
    print("ERROR:", e)
