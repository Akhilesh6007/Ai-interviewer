import { useEffect, useRef, useState, useId } from "react";
import api from "../services/api";

import {
  FaceDetector,
  FilesetResolver,
} from "@mediapipe/tasks-vision";

function VideoFeed({ sessionId }) {
  const videoRef = useRef(null);
  const previewId = useId();

  const [cameraError, setCameraError] = useState("");
  const [isCameraOn, setIsCameraOn] = useState(false);
  const [faceStatus, setFaceStatus] = useState("Initializing...");
  const [isWarning, setIsWarning] = useState(false);
  const [showPreview, setShowPreview] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let disposed = false;
    let stream = null;
    let detector = null;
    let intervalId = null;

    let pendingEvent = null;
    let consecutiveChecks = 0;
    let lastReportedEvent = null;

    const video = videoRef.current;

    setCameraError("");
    setIsCameraOn(false);
    setFaceStatus("Initializing...");
    setIsWarning(false);
    setIsLoading(true);

    // ========================================
    // 1. SAVE PROCTORING EVENT
    // ========================================

    const saveProctorEvent = async (
      eventType,
      severity,
      message
    ) => {
      if (disposed || !sessionId) return;

      try {
        await api.post(
          `/interview/${sessionId}/proctor-event`,
          {
            event_type: eventType,
            severity,
            message,
          }
        );
      } catch (error) {
        console.error(
          "Failed to save proctor event:",
          error.response?.status
        );
      }
    };

    // ========================================
    // 2. INITIALIZE MEDIAPIPE FACE DETECTOR
    // ========================================

    const setupFaceDetector = async () => {
      const vision = await FilesetResolver.forVisionTasks(
        "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@latest/wasm"
      );

      const modelAssetPath =
        "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/latest/blaze_face_short_range.tflite";

      if (disposed) return null;

      try {
        // Try GPU acceleration first

        return await FaceDetector.createFromOptions(
          vision,
          {
            baseOptions: {
              modelAssetPath,
              delegate: "GPU",
            },
            runningMode: "VIDEO",
          }
        );
      } catch (gpuError) {
        if (disposed) return null;

        console.warn(
          "GPU unavailable. Switching to CPU."
        );

        // CPU fallback

        return await FaceDetector.createFromOptions(
          vision,
          {
            baseOptions: {
              modelAssetPath,
              delegate: "CPU",
            },
            runningMode: "VIDEO",
          }
        );
      }
    };

    // ========================================
    // 3. STOP CAMERA
    // ========================================

    const stopCamera = () => {
      if (stream) {
        stream.getTracks().forEach((track) => {
          track.stop();
        });

        if (video?.srcObject === stream) {
          video.srcObject = null;
        }

        stream = null;
      }
    };

    // ========================================
    // 4. START CAMERA
    // ========================================

    const startCamera = async () => {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error("Camera API unavailable");
      }

      const cameraStream =
        await navigator.mediaDevices.getUserMedia({
          video: {
            width: { ideal: 640 },
            height: { ideal: 480 },
            facingMode: "user",
          },

          // Microphone is not required for MCQs
          audio: false,
        });

      // Handle component unmount during permission request

      if (disposed) {
        cameraStream.getTracks().forEach((track) => {
          track.stop();
        });

        return false;
      }

      stream = cameraStream;

      if (!video) {
        stopCamera();
        throw new Error("Video element unavailable");
      }

      video.srcObject = stream;

      await video.play();

      if (disposed) return false;

      setIsCameraOn(true);
      setCameraError("");

      // Detect unexpected camera disconnection

      stream.getVideoTracks().forEach((track) => {
        track.addEventListener(
          "ended",
          () => {
            if (disposed) return;

            clearInterval(intervalId);

            setIsCameraOn(false);
            setIsWarning(true);
            setIsLoading(false);
            setFaceStatus("Monitoring interrupted");

            setCameraError(
              "Camera disconnected or permission revoked."
            );

            saveProctorEvent(
              "CAMERA_ACCESS_DENIED",
              "high",
              "Camera disconnected during assessment"
            );

            stopCamera();
          },
          { once: true }
        );
      });

      return true;
    };

    // ========================================
    // 5. PROCESS FACE DETECTION RESULTS
    // ========================================

    const processWarning = (
      eventType,
      message
    ) => {
      setIsWarning(true);

      if (pendingEvent === eventType) {
        consecutiveChecks += 1;
      } else {
        pendingEvent = eventType;
        consecutiveChecks = 1;
      }

      // Require 3 consecutive detections before
      // reporting an incident.

      if (
        consecutiveChecks >= 3 &&
        lastReportedEvent !== eventType
      ) {
        lastReportedEvent = eventType;

        saveProctorEvent(
          eventType,
          "high",
          message
        );
      }
    };

    // ========================================
    // 6. CONTINUOUS FACE DETECTION
    // ========================================

    const detectFace = () => {
      if (
        disposed ||
        !video ||
        !detector ||
        video.readyState < 2 ||
        video.videoWidth === 0
      ) {
        return;
      }

      try {
        const result = detector.detectForVideo(
          video,
          performance.now()
        );

        const detections = result.detections || [];

        // No face detected

        if (detections.length === 0) {
          setFaceStatus("No face detected");

          processWarning(
            "NO_FACE",
            "Candidate face was not visible"
          );

          return;
        }

        // Multiple faces detected

        if (detections.length > 1) {
          setFaceStatus("Multiple faces detected");

          processWarning(
            "MULTIPLE_FACES",
            "Multiple faces detected during assessment"
          );

          return;
        }

        // Normal condition

        setFaceStatus("Face detected");
        setIsWarning(false);

        // Reset warning state after recovery

        pendingEvent = null;
        consecutiveChecks = 0;
        lastReportedEvent = null;
      } catch (error) {
        console.error("Face detection failed:", error);

        clearInterval(intervalId);

        setFaceStatus("Monitoring unavailable");
        setIsWarning(true);

        setCameraError(
          "Face detection failed. Please restart the assessment."
        );

        stopCamera();
        setIsCameraOn(false);
      }
    };

    // ========================================
    // 7. INITIALIZE PROCTORING
    // ========================================

    const initialize = async () => {
      try {
        setFaceStatus("Connecting camera...");

        const cameraStarted = await startCamera();

        if (!cameraStarted || disposed) return;
      } catch (error) {
        if (disposed) return;

        console.error("Camera error:", error);

        stopCamera();

        setCameraError(
          "Camera access denied or unavailable."
        );

        setIsCameraOn(false);
        setIsWarning(true);
        setIsLoading(false);
        setFaceStatus("Camera unavailable");

        saveProctorEvent(
          "CAMERA_ACCESS_DENIED",
          "high",
          "Camera access denied or camera unavailable"
        );

        return;
      }

      try {
        setFaceStatus("Loading face detector...");

        const createdDetector =
          await setupFaceDetector();

        if (disposed) {
          createdDetector?.close();
          return;
        }

        if (!createdDetector) {
          throw new Error("Detector unavailable");
        }

        detector = createdDetector;

        setIsLoading(false);
        setFaceStatus("Checking face...");

        // Check the camera every 1 second

        detectFace();

        intervalId = setInterval(
          detectFace,
          1000
        );
      } catch (error) {
        if (disposed) return;

        console.error(
          "Face detector initialization failed:",
          error
        );

        stopCamera();

        setIsCameraOn(false);
        setIsLoading(false);
        setIsWarning(true);

        setFaceStatus("Monitoring unavailable");

        setCameraError(
          "Unable to initialize AI face monitoring."
        );
      }
    };

    initialize();

    // ========================================
    // 8. CLEANUP WHEN LEAVING ASSESSMENT
    // ========================================

    return () => {
      disposed = true;

      if (intervalId) {
        clearInterval(intervalId);
      }

      stopCamera();

      if (detector) {
        detector.close();
        detector = null;
      }
    };
  }, [sessionId]);

  const isMonitoringActive =
    isCameraOn && !isLoading && !cameraError;

  // ========================================
  // 9. USER INTERFACE
  // ========================================

  return (
    <div
      className={`intervexa-proctor ${
        isWarning || cameraError
          ? "intervexa-proctor-warning"
          : ""
      }`}
    >
      {/* Header */}

      <div className="intervexa-proctor-header">
        <div className="intervexa-shield-icon">
          <svg
            width="22"
            height="22"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" />

            <path d="m9 12 2 2 4-4" />
          </svg>
        </div>

        <div>
          <h3>AI Proctoring</h3>
          <span>Assessment monitoring</span>
        </div>
      </div>

      {/* Live monitoring status */}

      <div
        className={`intervexa-monitor-status ${
          isWarning || cameraError
            ? "monitor-warning"
            : isMonitoringActive
              ? "monitor-active"
              : "monitor-loading"
        }`}
        role="status"
      >
        <span className="intervexa-status-dot" />

        {isWarning || cameraError
          ? "Attention Required"
          : isMonitoringActive
            ? "Monitoring Active"
            : "Initializing..."}
      </div>

      {/* Camera status */}

      <div className="intervexa-status-list">
        <div className="intervexa-status-row">
          <span>Camera</span>

          <strong
            className={
              isCameraOn
                ? "intervexa-success-text"
                : "intervexa-danger-text"
            }
          >
            {isCameraOn ? "Active" : "Inactive"}
          </strong>
        </div>

        {/* Face detection status */}

        <div className="intervexa-status-row">
          <span>Face Detection</span>

          <strong
            className={
              isWarning
                ? "intervexa-danger-text"
                : faceStatus === "Face detected"
                  ? "intervexa-success-text"
                  : "intervexa-neutral-text"
            }
            aria-live="polite"
          >
            {faceStatus}
          </strong>
        </div>

        {/* Microphone status */}

        <div className="intervexa-status-row">
          <span>Microphone</span>

          <strong className="intervexa-neutral-text">
            Disabled
          </strong>
        </div>
      </div>

      {/* Camera remains mounted at all times */}

      <div
        id={previewId}
        className={
          showPreview
            ? "intervexa-camera-visible"
            : "intervexa-camera-background"
        }
        aria-hidden={!showPreview}
      >
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className="intervexa-camera-video"
        />
      </div>

      {/* Camera error */}

      {cameraError && (
        <div
          className="intervexa-camera-error"
          role="alert"
        >
          {cameraError}
        </div>
      )}

      {/* Show/Hide camera preview */}

      <button
        type="button"
        className="intervexa-preview-button"
        disabled={!isCameraOn}
        aria-expanded={showPreview}
        aria-controls={previewId}
        onClick={() =>
          setShowPreview((previous) => !previous)
        }
      >
        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <rect
            x="3"
            y="5"
            width="13"
            height="14"
            rx="2"
          />

          <path d="m16 10 5-3v10l-5-3" />
        </svg>

        {showPreview
          ? "Hide Camera Preview"
          : "Show Camera Preview"}
      </button>

      {/* Monitoring instructions */}

      <div className="intervexa-proctor-note">
        Your camera remains active during the
        assessment even when the preview is hidden.
        Keep your face visible.
      </div>
    </div>
  );
}

export default VideoFeed;