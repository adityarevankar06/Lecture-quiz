import { useEffect, useRef, useState } from "react";
import { logEvent, downloadLog } from "./api";

const TIMER_SECONDS = 20;  // time allowed per question
const MIN_WATCHED = 0.6;   // ask only if this share of the covered video was actually watched

const fmt = (s) => {
  if (!isFinite(s)) return "0:00";
  return `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
};

const fsElement = () => document.fullscreenElement || document.webkitFullscreenElement;
const exitFs = () => {
  if (fsElement()) (document.exitFullscreen || document.webkitExitFullscreen).call(document);
};

export default function QuizPlayer({ lecture }) {
  const wrapRef = useRef(null);
  const videoRef = useRef(null);
  const lastTime = useRef(0);
  const autoPaused = useRef(false);
  const shownAt = useRef(0);
  const ptr = useRef(0);               // next stop to consider; only moves forward, so nothing repeats
  const activeRef = useRef(null);      // the stop currently being asked
  const queueRef = useRef([]);         // questions still to ask at this stop
  const totalRef = useRef(0);
  const watched = useRef(new Set());   // whole seconds of video played normally

  const stops = lecture.questions;     // each item is a stop with a list of questions
  const totalQuestions = stops.reduce((n, s) => n + s.questions.length, 0);

  const [current, setCurrent] = useState(null);
  const [qInfo, setQInfo] = useState({ n: 0, total: 0 });
  const [selected, setSelected] = useState(null);
  const [feedback, setFeedback] = useState(null);
  const [timeLeft, setTimeLeft] = useState(TIMER_SECONDS);
  const [results, setResults] = useState([]);
  const [ended, setEnded] = useState(false);
  const [pos, setPos] = useState(0);
  const [dur, setDur] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [vol, setVol] = useState(1);
  const [isFs, setIsFs] = useState(false);

  const watchedFraction = (stop) => {
    const a = Math.floor(stop.seg_start);
    const b = Math.floor(stop.time);
    if (b <= a) return 1;
    let n = 0;
    for (let s = a; s < b; s++) if (watched.current.has(s)) n++;
    return n / (b - a);
  };

  const presentNext = () => {
    const q = queueRef.current.shift();
    setCurrent(q);
    setQInfo({ n: totalRef.current - queueRef.current.length, total: totalRef.current });
    setSelected(null);
    setFeedback(null);
    setTimeLeft(TIMER_SECONDS);
    shownAt.current = performance.now();
    logEvent("question_shown", {
      id: q.id,
      stop: activeRef.current.id,
      segment: q.segment_id,
      statement: q.statement,
      videoTime: videoRef.current.currentTime,
      fullscreen: !!fsElement(),
    });
  };

  const showStop = (stop, frac) => {
    activeRef.current = stop;
    queueRef.current = [...stop.questions];
    totalRef.current = stop.questions.length;
    autoPaused.current = true;
    videoRef.current.pause();
    logEvent("stop_reached", {
      id: stop.id,
      videoTime: videoRef.current.currentTime,
      watchedFraction: +frac.toFixed(2),
      questions: stop.questions.length,
    });
    presentNext();
  };

  const checkStops = (now) => {
    while (ptr.current < stops.length && now >= stops[ptr.current].time) {
      const stop = stops[ptr.current];
      ptr.current += 1;                       // never revisit this stop
      if (activeRef.current) {
        logEvent("stop_skipped_busy", { id: stop.id });
        continue;
      }
      const frac = watchedFraction(stop);
      if (frac < MIN_WATCHED) {
        logEvent("stop_skipped_not_watched", { id: stop.id, watchedFraction: +frac.toFixed(2) });
        continue;
      }
      showStop(stop, frac);
      break;
    }
  };

  const onTimeUpdate = () => {
    const v = videoRef.current;
    const t = v.currentTime;
    const d = t - lastTime.current;
    if (!v.paused && d > 0 && d < 1.5) watched.current.add(Math.floor(lastTime.current));
    lastTime.current = t;
    setPos(t);
    checkStops(t);
  };

  const onEnded = () => {
    logEvent("video_ended");
    checkStops(Infinity);
    setEnded(true);
    if (!activeRef.current) exitFs();         // show the summary below the player
  };

  const togglePlay = () => {
    const v = videoRef.current;
    if (activeRef.current) return;
    if (v.paused) v.play().catch(() => {});
    else v.pause();
  };

  const toggleFullscreen = () => {
    const el = wrapRef.current;
    if (fsElement()) exitFs();
    else (el.requestFullscreen || el.webkitRequestFullscreen).call(el);
  };

  // Full screen state
  useEffect(() => {
    const h = () => {
      const on = !!fsElement();
      setIsFs(on);
      logEvent(on ? "fullscreen_enter" : "fullscreen_exit", { videoTime: videoRef.current?.currentTime });
    };
    document.addEventListener("fullscreenchange", h);
    document.addEventListener("webkitfullscreenchange", h);
    return () => {
      document.removeEventListener("fullscreenchange", h);
      document.removeEventListener("webkitfullscreenchange", h);
    };
  }, []);

  // Countdown
  useEffect(() => {
    if (!current || feedback) return;
    if (timeLeft <= 0) {
      submit(true);
      return;
    }
    const id = setTimeout(() => setTimeLeft((t) => t - 1), 1000);
    return () => clearTimeout(id);
  }, [current, feedback, timeLeft]);

  // Tab focus tracking
  useEffect(() => {
    logEvent("session_start", { lecture: lecture.id });
    const h = () =>
      logEvent(document.hidden ? "tab_hidden" : "tab_visible", {
        videoTime: videoRef.current?.currentTime,
      });
    document.addEventListener("visibilitychange", h);
    return () => document.removeEventListener("visibilitychange", h);
  }, [lecture]);

  const choose = (val) => {
    if (feedback) return;
    setSelected(val);
    logEvent("answer_selected", { value: val });
    submit(false, val);
  };

  const submit = (timedOut = false, value = selected) => {
    const responseMs = Math.round(performance.now() - shownAt.current);
    const answered = value !== null;
    const correct = answered && value === current.answer;
    logEvent(timedOut ? "question_timeout" : "answer_submitted", {
      id: current.id,
      stop: activeRef.current?.id,
      segment: current.segment_id,
      selected: value,
      correct,
      responseMs,
    });
    setResults((r) => [...r, { concept: current.concept, correct }]);
    setFeedback({ correct, answered });
  };

  const next = () => {
    if (queueRef.current.length > 0) {        // more questions at this stop
      presentNext();
      return;
    }
    activeRef.current = null;                 // stop finished: resume the video
    setCurrent(null);
    setFeedback(null);
    autoPaused.current = false;
    const v = videoRef.current;
    if (!v.ended) v.play().catch(() => {});
    else exitFs();
  };

  const score = results.filter((r) => r.correct).length;
  const byConcept = {};
  for (const r of results) {
    const k = r.concept || "General";
    byConcept[k] = byConcept[k] || { c: 0, n: 0 };
    byConcept[k].n += 1;
    if (r.correct) byConcept[k].c += 1;
  }

  return (
    <section>
      <div className="video-wrap" ref={wrapRef}>
        <video
          ref={videoRef}
          src={lecture.videoUrl}
          playsInline
          onClick={togglePlay}
          onLoadedMetadata={() => setDur(videoRef.current.duration)}
          onTimeUpdate={onTimeUpdate}
          onEnded={onEnded}
          onPlay={() => {
            setPlaying(true);
            setEnded(false);
            logEvent("video_play", { videoTime: videoRef.current.currentTime });
          }}
          onPause={() => {
            setPlaying(false);
            logEvent(autoPaused.current ? "video_auto_pause" : "video_pause", {
              videoTime: videoRef.current.currentTime,
            });
          }}
          onSeeking={() => {
            const to = videoRef.current.currentTime;
            logEvent("video_seek", {
              from: lastTime.current,
              to,
              direction: to < lastTime.current ? "back" : "forward",
            });
            lastTime.current = to;
          }}
        />

        <div className="controls">
          <button onClick={togglePlay}>{playing ? "Pause" : "Play"}</button>
          <input
            type="range"
            min="0"
            max={dur || 0}
            step="0.1"
            value={pos}
            onChange={(e) => {
              if (activeRef.current) return;
              videoRef.current.currentTime = Number(e.target.value);
            }}
          />
          <span className="time">{fmt(pos)} / {fmt(dur)}</span>
          <input
            className="volume"
            type="range"
            min="0"
            max="1"
            step="0.05"
            value={vol}
            onChange={(e) => {
              const val = Number(e.target.value);
              videoRef.current.volume = val;
              setVol(val);
            }}
          />
          <button onClick={toggleFullscreen}>{isFs ? "Exit full screen" : "Full screen"}</button>
        </div>

        {current && (
          <div className="panel">
            <div className="card">
              <div className="meta">
                <span>{current.concept} · Question {qInfo.n} of {qInfo.total}</span>
                <span className={timeLeft <= 5 && !feedback ? "timer low" : "timer"}>
                  {feedback ? "" : `${Math.max(timeLeft, 0)}s`}
                </span>
              </div>
              <p className="statement">{current.statement}</p>
              <div className="choices">
                {[true, false].map((val) => (
                  <button
                    key={String(val)}
                    className={selected === val ? "choice selected" : "choice"}
                    onClick={() => choose(val)}
                    disabled={!!feedback}
                  >
                    {val ? "True" : "False"}
                  </button>
                ))}
              </div>
              {feedback && (
                <div className={feedback.correct ? "feedback ok" : "feedback bad"}>
                  <strong>
                    {!feedback.answered ? "Time is up." : feedback.correct ? "Correct." : "Not quite."}
                  </strong>{" "}
                  The answer is {current.answer ? "True" : "False"}. {current.explanation}
                  <div>
                    <button className="primary" onClick={next}>
                      {queueRef.current.length > 0 ? "Next question" : "Continue video"}
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      <p className="status">
        Questions answered: {results.length} of {totalQuestions} · Score: {score}
      </p>

      {ended && !current && (
        <div className="summary">
          <h2>Session summary</h2>
          <p>Score: {score} of {results.length}</p>
          <ul>
            {Object.entries(byConcept).map(([k, v]) => (
              <li key={k}>{k}: {v.c} of {v.n}</li>
            ))}
          </ul>
        </div>
      )}

      <button onClick={() => downloadLog(lecture.id)}>Download session log</button>
    </section>
  );
}
