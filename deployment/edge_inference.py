import time
import os
import sys
import pandas as pd
import numpy as np
import joblib
import yaml

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import settings, logger
from modules.features import FeatureEngineer
from modules.thresholding import ThresholdOptimizer


class EdgeInference:
    """Headless edge anomaly inference daemon for Raspberry Pi or Linux gateways."""

    def __init__(self, config_path: str = None):
        if config_path is None:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.abspath(os.path.join(script_dir, ".."))
            config_path = os.path.join(project_root, "config", "config.yaml")

        self.config_path = config_path
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)

        project_root = os.path.dirname(os.path.dirname(os.path.abspath(self.config_path)))
        self.model_path = os.path.join(project_root, self.config['training']['model_save_path'])
        self.scaler_path = os.path.join(project_root, self.config['training']['scaler_save_path'])

        self.model = joblib.load(os.path.join(self.model_path, "isolation_forest.joblib"))
        self.scaler = joblib.load(self.scaler_path)

        self.fe = FeatureEngineer(config_path)
        self.to = ThresholdOptimizer(config_path)

        self.buffer = []
        self.window_size = self.config['preprocessing']['window_sizes'][1]
        self.threshold = settings.ANOMALY_SCORE_THRESHOLD

    def read_sensor(self):
        """Simulates current reading from ADC/GPIO sensor interface."""
        return pd.Timestamp.now(), max(0.0, float(np.random.normal(0.5, 0.1)))

    def run(self):
        logger.info("Starting PowerTrace Edge Inference Engine...")
        logger.info("Press Ctrl+C to stop execution.")

        try:
            while True:
                timestamp, current = self.read_sensor()
                self.buffer.append({'timestamp': timestamp, 'current_A': current})

                if len(self.buffer) > self.window_size:
                    self.buffer.pop(0)

                if len(self.buffer) == self.window_size:
                    df_win = pd.DataFrame(self.buffer)

                    feats = self.fe.extract_features(df_win)
                    feat_vector = pd.DataFrame([feats]).fillna(0)
                    X_scaled = self.scaler.transform(feat_vector)

                    score = float(self.model.decision_function(X_scaled)[0])
                    is_anomaly = score < self.threshold

                    if is_anomaly:
                        logger.warning(f"ANOMALY DETECTED! Score: {score:.3f} | Time: {timestamp}")
                        with open("anomalies.log", "a", encoding="utf-8") as log:
                            log.write(f"{timestamp},{score},{current}\n")
                    else:
                        if int(timestamp.timestamp()) % 10 == 0:
                            logger.debug(f"Normal operating status. Anomaly score: {score:.3f}")

                time.sleep(1)

        except KeyboardInterrupt:
            logger.info("Stopping Edge Inference Engine...")


if __name__ == "__main__":
    edge = EdgeInference()
    edge.run()
