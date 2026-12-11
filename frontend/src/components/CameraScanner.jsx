
import { useEffect, useRef, useState } from "react";
import "./CameraScanner.css";

const API_URL = "http://127.0.0.1:8000/api/ocr/extract";

export default function CameraScanner({ onScanComplete }) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const [cameraOn, setCameraOn] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  
async function startCamera() {
  setError("");

  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment" },
      audio: false,
    });

    streamRef.current = stream;
    setCameraOn(true);
  } catch (err) {
    setError(
      "Unable to access camera. Check browser permission and camera availability."
    );
  }
}

useEffect(() => {
  if (cameraOn && videoRef.current && streamRef.current) {
    videoRef.current.srcObject = streamRef.current;

    videoRef.current.play().catch(() => {
      setError("Unable to start camera preview. Please try again.");
    });
  }
}, [cameraOn]);

  function stopCamera() {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }

    setCameraOn(false);
  }

  async function captureAndScan() {
    if (!videoRef.current || !videoRef.current.videoWidth) {
      setError("Camera is not ready. Please try again.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const video = videoRef.current;
      const canvas = document.createElement("canvas");

      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;

      const context = canvas.getContext("2d");
      context.drawImage(video, 0, 0, canvas.width, canvas.height);

      const blob = await new Promise((resolve) =>
        canvas.toBlob(resolve, "image/jpeg", 0.9)
      );

      if (!blob) throw new Error("Image capture failed.");

      const formData = new FormData();
      formData.append("file", blob, "camera-label.jpg");

      const response = await fetch(API_URL, {
        method: "POST",
        body: formData,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Label scanning failed.");
      }

      onScanComplete?.(result);
      stopCamera();
    } catch (err) {
      setError(err.message || "Could not scan the food label.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  return (
    <section className="ll-camera">
      <div className="ll-camera-heading">
        <div>
          <span className="ll-camera-eyebrow">LIFELENS AI · SMART SCAN</span>
          <h2>Scan your food label</h2>
          <p>
            Position the ingredients or nutrition label inside the frame.
            Keep it clear and well lit for better text recognition.
          </p>
        </div>
        <div className="ll-camera-icon">⌗</div>
      </div>

      <div className="ll-camera-layout">
        <div className="ll-camera-preview">
          <div className="ll-camera-topline">
            <span>LIVE CAMERA PREVIEW</span>
            <span className={cameraOn ? "ll-camera-live" : "ll-camera-idle"}>
              <i />
              {cameraOn ? "LIVE" : "STANDBY"}
            </span>
          </div>

          <div className={`ll-camera-screen ${cameraOn ? "is-active" : ""}`}>
            {cameraOn ? (
              <>
                <video
  ref={videoRef}
  autoPlay
  playsInline
  muted
  onLoadedMetadata={() => setError("")}
  className="ll-camera-video"
/>
              
                <div className="ll-scan-frame">
                  <span className="corner tl" />
                  <span className="corner tr" />
                  <span className="corner bl" />
                  <span className="corner br" />
                  <div className="ll-scan-line" />
                </div>
                <div className="ll-camera-hint">
                  Align the food label within the frame
                </div>
              </>
            ) : (
              <div className="ll-camera-placeholder">
                <div className="ll-camera-placeholder-icon">⌗</div>
                <h3>Your camera preview appears here</h3>
                <p>Start your camera to scan a packaged-food label.</p>
                <button
                  type="button"
                  className="ll-camera-primary"
                  onClick={startCamera}
                >
                  Start camera
                </button>
              </div>
            )}
          </div>

          <div className="ll-camera-controls">
            {cameraOn ? (
              <>
                <button
                  type="button"
                  className="ll-camera-primary"
                  onClick={captureAndScan}
                  disabled={loading}
                >
                  {loading ? "Processing label..." : "Capture and scan"}
                </button>
                <button
                  type="button"
                  className="ll-camera-secondary"
                  onClick={stopCamera}
                  disabled={loading}
                >
                  Stop camera
                </button>
              </>
            ) : (
              <span className="ll-camera-note">
                Camera access is requested only when you start scanning.
              </span>
            )}
          </div>
        </div>

        <aside className="ll-camera-guide">
          <span className="ll-camera-eyebrow">SCANNING GUIDE</span>
          <h3>Get a clearer scan</h3>

          <div className="ll-guide-step">
            <span>01</span>
            <div>
              <strong>Hold steady</strong>
              <p>Keep your phone or label still while capturing.</p>
            </div>
          </div>

          <div className="ll-guide-step">
            <span>02</span>
            <div>
              <strong>Use good lighting</strong>
              <p>Avoid glare, shadows and blurry text.</p>
            </div>
          </div>

          <div className="ll-guide-step">
            <span>03</span>
            <div>
              <strong>Show the full label</strong>
              <p>Keep the ingredient or nutrition text visible.</p>
            </div>
          </div>

          <div className="ll-ocr-note">
            <span>✦</span>
            <p>
              <strong>What happens next?</strong>
              <br />
              RapidOCR reads the label text. You can review the recognised
              text before ingredient analysis.
            </p>
          </div>
        </aside>
      </div>

      {loading && (
        <div className="ll-camera-processing" role="status">
          <span className="ll-processing-dot" />
          Reading your food label...
        </div>
      )}

      {error && (
        <div className="ll-camera-error" role="alert">
          {error}
        </div>
      )}
    </section>
  );
}
