/* script.js - Siri Waveform, Web Audio API, and Wake Word logic for Chrissy AI */

document.addEventListener('DOMContentLoaded', () => {
    // ----------------- DOM ELEMENTS -----------------
    const canvas = document.getElementById('waveform-canvas');
    const ctx = canvas.getContext('2d');
    const userInput = document.getElementById('user-input');
    const sendButton = document.getElementById('send-button');
    const micButton = document.getElementById('mic-button');
    const stopButton = document.getElementById('stop-button');
    const stopButtonContainer = document.getElementById('stop-button-container');
    const handsFreeToggle = document.getElementById('hands-free-toggle');
    const chatLog = document.getElementById('chat-log');
    const chatLogWrapper = document.getElementById('chat-log-wrapper');
    const ttsAudioPlayer = document.getElementById('tts-audio-player');

    // ----------------- AUDIO VISUALIZATION GLOBALS -----------------
    let audioContext = null;
    let micAnalyser = null;
    let audioAnalyser = null;
    let micStream = null;
    let audioSourceNode = null;
    
    let audioLevel = 0.05; // Resting amplitude level
    let targetAudioLevel = 0.05;
    let phase = 0;
    
    // Resize Canvas to fit its container
    function resizeCanvas() {
        const rect = canvas.getBoundingClientRect();
        canvas.width = rect.width * window.devicePixelRatio;
        canvas.height = rect.height * window.devicePixelRatio;
        ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
    }
    
    window.addEventListener('resize', resizeCanvas);
    resizeCanvas();

    // ----------------- SIRI SINE WAVE ANIMATION -----------------
    class SineWave {
        constructor(color, opacity, frequency, amplitudeMod, speed) {
            this.color = color;
            this.opacity = opacity;
            this.frequency = frequency;
            this.amplitudeMod = amplitudeMod;
            this.speed = speed;
        }

        draw(width, height, phase, currentLevel) {
            ctx.beginPath();
            ctx.strokeStyle = this.color;
            ctx.globalAlpha = this.opacity;
            ctx.lineWidth = this.amplitudeMod > 0.5 ? 2 : 1.2;

            const midY = height / 2;
            const maxAmplitude = height * 0.45 * this.amplitudeMod * currentLevel;

            for (let x = 0; x < width; x++) {
                // Smooth tapering at the screen boundaries (Gaussian envelope)
                const taper = Math.exp(-Math.pow((x - width / 2) / (width * 0.35), 2));
                const y = midY + Math.sin(x * this.frequency + phase * this.speed) * maxAmplitude * taper;
                if (x === 0) {
                    ctx.moveTo(x, y);
                } else {
                    ctx.lineTo(x, y);
                }
            }
            ctx.stroke();
        }
    }

    // Creating beautiful overlapping Siri waves (Cyan, Magenta, Violet, White)
    const waves = [
        new SineWave('#06b6d4', 0.85, 0.007, 1.0, 1.2),  // Primary Cyan
        new SineWave('#8b5cf6', 0.65, 0.011, 0.7, -1.5), // Violet
        new SineWave('#ec4899', 0.45, 0.005, 0.5, 0.8),  // Magenta
        new SineWave('#a5f3fc', 0.30, 0.015, 0.3, -2.2), // Ice Blue
        new SineWave('#ffffff', 0.20, 0.009, 0.15, 1.0)  // Core White
    ];

    function animate() {
        const width = canvas.width / window.devicePixelRatio;
        const height = canvas.height / window.devicePixelRatio;

        ctx.clearRect(0, 0, width, height);

        // Smoothly interpolate current audio level towards target level (inertia)
        audioLevel += (targetAudioLevel - audioLevel) * 0.15;

        // Draw each wave
        waves.forEach(wave => wave.draw(width, height, phase, audioLevel));

        // Increment phase for horizontal movement
        // Speed up the waves when there is active audio
        phase += 0.03 * (1.0 + audioLevel * 3);

        requestAnimationFrame(animate);
    }
    
    // Start animation loop
    animate();

    // ----------------- WEB AUDIO API ANALYZERS -----------------
    // Initialize AudioContext on first user click (browser security requirement)
    function initAudioContext() {
        if (!audioContext) {
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
            
            // Connect HTML5 Audio node to analyze TTS playback
            audioAnalyser = audioContext.createAnalyser();
            audioAnalyser.fftSize = 256;
            audioSourceNode = audioContext.createMediaElementSource(ttsAudioPlayer);
            audioSourceNode.connect(audioAnalyser);
            audioSourceNode.connect(audioContext.destination);
            
            // Run real-time frequency analysis
            setInterval(analyzeAudioOutput, 30);
        }
        if (audioContext.state === 'suspended') {
            audioContext.resume();
        }
    }

    // Capture microphone volume
    async function startMicMonitoring() {
        try {
            initAudioContext();
            if (!micStream) {
                micStream = await navigator.mediaDevices.getUserMedia({ audio: true });
                const micSource = audioContext.createMediaStreamSource(micStream);
                micAnalyser = audioContext.createAnalyser();
                micAnalyser.fftSize = 256;
                micSource.connect(micAnalyser);
                setInterval(analyzeMicInput, 30);
            }
        } catch (err) {
            console.warn("Microphone access denied or unavailable:", err);
        }
    }

    function analyzeMicInput() {
        if (!micAnalyser || isSpeechPlaying()) return;
        
        const dataArray = new Uint8Array(micAnalyser.frequencyBinCount);
        micAnalyser.getByteFrequencyData(dataArray);
        
        // Calculate average amplitude
        let sum = 0;
        for (let i = 0; i < dataArray.length; i++) {
            sum += dataArray[i];
        }
        const average = sum / dataArray.length;
        
        // Map average volume [0, 255] to visual amplitude range [0.05, 1.0]
        if (isVoiceSessionActive) {
            targetAudioLevel = 0.05 + (average / 255) * 1.5;
        } else {
            // Flatten if not actively listening or speaking
            targetAudioLevel = 0.05;
        }
    }

    function analyzeAudioOutput() {
        if (!audioAnalyser || ttsAudioPlayer.paused) {
            if (!isVoiceSessionActive) targetAudioLevel = 0.05;
            return;
        }
        
        const dataArray = new Uint8Array(audioAnalyser.frequencyBinCount);
        audioAnalyser.getByteFrequencyData(dataArray);
        
        let sum = 0;
        for (let i = 0; i < dataArray.length; i++) {
            sum += dataArray[i];
        }
        const average = sum / dataArray.length;
        
        // Animate wave in sync with speaker output
        targetAudioLevel = 0.05 + (average / 255) * 1.8;
    }

    function isSpeechPlaying() {
        return ttsAudioPlayer && !ttsAudioPlayer.paused;
    }

    // ----------------- CHRISSY SPEECH RECOGNITION (WAKE & DICTATE) -----------------
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    let mainRecognition = null;
    let wakeWordRecognition = null;
    let isVoiceSessionActive = false;
    let wakeWordTimer = null;

    // Siri-Style Advanced Trigger State Variables
    let wakeWordDebounceTimer = null;
    let pendingWakeQuery = "";

    // Wake Word Recognition Loop
    function setupWakeWordListener() {
        if (!SpeechRecognition) {
            console.error("Speech Recognition API is not supported in this browser.");
            return;
        }

        wakeWordRecognition = new SpeechRecognition();
        wakeWordRecognition.continuous = true;
        wakeWordRecognition.interimResults = true;
        wakeWordRecognition.lang = 'en-US';

        wakeWordRecognition.onstart = () => {
            console.log("[Wake Word] Active – listening for 'Chrissy'...");
        };

        wakeWordRecognition.onresult = (event) => {
            if (isVoiceSessionActive) return; // Skip if already talking
            
            for (let i = event.resultIndex; i < event.results.length; ++i) {
                const transcript = event.results[i][0].transcript.toLowerCase();
                const isFinal = event.results[i].isFinal;
                console.log("[Wake Word Heard] (final=" + isFinal + "):", transcript);
                
                const wakeWords = [
                    "chrissy", "chrisy", "christy", "crissy", "chrisi", "crazy", "christie",
                    "krissy", "kristy", "gracie", "greasy", "crisis", "chrysler", "tracy",
                    "christian", "prissy", "grizzy", "cressy", "criss", "chris", "chrys",
                    "receipt", "creasy", "kris", "christi", "christin", "kristi", "kristie",
                    "chriss", "chrisey", "crisey", "chrissy's", "chrisy's", "christie's", "tracey",
                    "chrissi", "crisy", "chrysi", "chrissie", "krissi", "krissie", "chrisie",
                    "hey chrissy", "hey chrisy", "hey christy", "hey crissy", "hey christie",
                    "hey chris", "okay chrissy", "ok chrissy"
                ];
                
                let triggeredWord = null;
                for (const w of wakeWords) {
                    if (transcript.includes(w)) {
                        triggeredWord = w;
                        break;
                    }
                }

                if (triggeredWord) {
                    const idx = transcript.indexOf(triggeredWord);
                    const afterText = transcript.substring(idx + triggeredWord.length).trim();
                    let cleanQuery = afterText.replace(/^[,\s.?!]+/, "").trim();
                    
                    // CASE 1: The user spoke their question fluently after saying the wake word
                    if (cleanQuery.length > 2) {
                        pendingWakeQuery = cleanQuery;
                        userInput.value = cleanQuery; // Show transcription live in the text input
                        userInput.placeholder = "Listening... (will send after 3s break)";
                        
                        if (wakeWordDebounceTimer) clearTimeout(wakeWordDebounceTimer);
                        
                        // Wait for a 3-second break (3000ms of silence) to let them complete their sentence
                        wakeWordDebounceTimer = setTimeout(() => {
                            console.log("🚀 Submitting direct debounced wake query:", pendingWakeQuery);
                            isVoiceSessionActive = true;
                            
                            if (wakeWordRecognition) {
                                try { wakeWordRecognition.stop(); } catch(e) {}
                            }
                            
                            // Play positive chirp and submit
                            playAlertSound();
                            setTimeout(() => {
                                sendQuery(pendingWakeQuery);
                            }, 300);
                        }, 3000);
                        
                    } else {
                        // CASE 2: The user just said "Chrissy" and paused, or the result is final and query-less
                        if (isFinal || cleanQuery.length === 0) {
                            if (wakeWordDebounceTimer) {
                                clearTimeout(wakeWordDebounceTimer);
                                wakeWordDebounceTimer = null;
                            }
                            console.log("🔥 Direct wake word matched! Opening active dictate session...");
                            triggerWakeUp();
                            break;
                        }
                    }
                }
            }
        };

        wakeWordRecognition.onerror = (event) => {
            console.error("[Wake Word Error]:", event.error);
        };

        wakeWordRecognition.onend = () => {
            // Keep always-on running if enabled, restart with slight delay to allow clean cleanup
            if (handsFreeToggle.checked && !isVoiceSessionActive) {
                setTimeout(() => {
                    try {
                        wakeWordRecognition.start();
                    } catch (e) {
                        console.log("[Wake Word Restart Info]:", e);
                    }
                }, 300);
            }
        };
    }

    // Active Query Dictation Loop
    function setupMainDictation() {
        mainRecognition = new SpeechRecognition();
        mainRecognition.continuous = false;
        mainRecognition.interimResults = true;
        mainRecognition.lang = 'en-US';

        mainRecognition.onstart = () => {
            isVoiceSessionActive = true;
            micButton.classList.add('listening');
            userInput.placeholder = "Listening...";
            startMicMonitoring();
        };

        mainRecognition.onresult = (event) => {
            const currentResult = event.results[0][0].transcript;
            userInput.value = currentResult;
        };

        mainRecognition.onerror = (event) => {
            console.error("[Dictation Error]:", event.error);
            resetVoiceSession();
        };

        mainRecognition.onend = () => {
            const finalQuery = userInput.value.trim();
            if (finalQuery) {
                sendQuery(finalQuery);
            } else {
                resetVoiceSession();
            }
        };
    }

    function triggerWakeUp() {
        if (isVoiceSessionActive) return;
        isVoiceSessionActive = true; // Set active immediately to prevent wakeWordRecognition from restarting onend
        
        // Clean any pending wake query debounce timers
        if (wakeWordDebounceTimer) {
            clearTimeout(wakeWordDebounceTimer);
            wakeWordDebounceTimer = null;
        }
        pendingWakeQuery = "";

        // Stop background wake listener
        if (wakeWordRecognition) {
            try { wakeWordRecognition.stop(); } catch(e) {}
        }

        // Play wake-up chime
        playAlertSound();
        
        // Speak a verbal acknowledgment so the user knows Chrissy heard them
        speakAcknowledgment();

        // Show visual feedback immediately
        micButton.classList.add('listening');
        userInput.placeholder = "Chrissy heard you! Listening for your question...";

        // Start active recording after acknowledgment plays (~1 second)
        setTimeout(() => {
            if (mainRecognition) {
                try { mainRecognition.start(); } catch(e) {
                    console.log("[Main dictation start error]:", e);
                    resetVoiceSession();
                }
            }
        }, 1000);
    }

    function resetVoiceSession() {
        isVoiceSessionActive = false;
        micButton.classList.remove('listening');
        userInput.placeholder = "Ask Chrissy or describe your symptoms here...";
        targetAudioLevel = 0.05;
        
        // Clean any pending wake query debounce timers
        if (wakeWordDebounceTimer) {
            clearTimeout(wakeWordDebounceTimer);
            wakeWordDebounceTimer = null;
        }
        pendingWakeQuery = "";

        // Resume background wake listener if toggle remains checked
        if (handsFreeToggle.checked && wakeWordRecognition) {
            try { wakeWordRecognition.start(); } catch(e) {}
        }
    }

    // Play a synthetic notification chirp via audio context
    function playAlertSound() {
        initAudioContext();
        const osc = audioContext.createOscillator();
        const gainNode = audioContext.createGain();
        
        osc.connect(gainNode);
        gainNode.connect(audioContext.destination);
        
        osc.type = 'sine';
        osc.frequency.setValueAtTime(600, audioContext.currentTime);
        osc.frequency.exponentialRampToValueAtTime(1200, audioContext.currentTime + 0.15);
        
        gainNode.gain.setValueAtTime(0.2, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.15);
        
        osc.start();
        osc.stop(audioContext.currentTime + 0.15);
    }

    // Pre-cached acknowledgment audio using the same Emma Neural TTS voice as responses
    let ackAudioUrl = null;
    let ackAudioReady = false;

    // Pre-generate the acknowledgment clip on page load so it plays instantly
    (async function preloadAcknowledgment() {
        try {
            const resp = await fetch('/api/tts', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: "Yes, I'm listening." })
            });
            const data = await resp.json();
            if (data.audio_url) {
                ackAudioUrl = data.audio_url;
                // Pre-load the audio into browser cache
                const preload = new Audio(ackAudioUrl);
                preload.preload = 'auto';
                preload.load();
                ackAudioReady = true;
                console.log("✅ Acknowledgment voice pre-cached (Emma Neural)");
            }
        } catch(e) {
            console.log("[Ack preload info]:", e);
        }
    })();

    // Play the pre-cached acknowledgment using the same female TTS voice
    function speakAcknowledgment() {
        if (ackAudioReady && ackAudioUrl) {
            const ackPlayer = new Audio(ackAudioUrl);
            ackPlayer.volume = 0.85;
            ackPlayer.play().catch(e => console.log("[Ack play info]:", e));
        }
    }

    // Setup speech modules
    if (SpeechRecognition) {
        setupWakeWordListener();
        setupMainDictation();
    }

    // ----------------- WAKE-WORD TOGGLE -----------------
    handsFreeToggle.addEventListener('change', () => {
        initAudioContext();
        if (handsFreeToggle.checked) {
            if (wakeWordRecognition) {
                try { wakeWordRecognition.start(); } catch(e) {}
            }
            startMicMonitoring();
        } else {
            if (wakeWordRecognition) {
                try { wakeWordRecognition.stop(); } catch(e) {}
            }
            resetVoiceSession();
        }
    });

    // Auto-enable wake word listener on page load (no need to flip the toggle)
    setTimeout(() => {
        if (SpeechRecognition && wakeWordRecognition) {
            handsFreeToggle.checked = true;
            initAudioContext();
            try {
                wakeWordRecognition.start();
                startMicMonitoring();
                console.log("✅ Wake word listener auto-started. Say 'Chrissy' to activate!");
            } catch(e) {
                console.log("[Auto-start wake word info]:", e);
            }
        }
    }, 1500);

    // Mic button click toggles active dictate session
    micButton.addEventListener('click', () => {
        initAudioContext();
        if (isVoiceSessionActive) {
            if (mainRecognition) {
                try { mainRecognition.stop(); } catch(e) {}
            }
        } else {
            triggerWakeUp();
        }
    });

    // Stop speaking button halts playback immediately
    stopButton.addEventListener('click', () => {
        if (ttsAudioPlayer) {
            ttsAudioPlayer.pause();
            ttsAudioPlayer.currentTime = 0;
        }
        targetAudioLevel = 0.05;
        resetVoiceSession(); // allow wake-word trigger to resume if active
    });

    // Synchronize stop button behavior with audio playback states
    ttsAudioPlayer.addEventListener('ended', () => {
        if (!isVoiceSessionActive) targetAudioLevel = 0.05;
        resetVoiceSession();
    });

    // ----------------- CHAT CORE LOGIC -----------------
    function appendMessage(sender, text) {
        const turnDiv = document.createElement('div');
        turnDiv.className = `chat-turn ${sender}-turn`;
        
        const avatar = document.createElement('span');
        avatar.className = 'avatar-tag';
        avatar.textContent = sender === 'assistant' ? '🩺 Chrissy' : '👤 You';
        
        const content = document.createElement('p');
        content.className = 'message-content';
        
        // Specifically strip single/double asterisks surrounding the name Chrissy or Chrisy
        let parsedText = text.replace(/\*\*chrissy\*\*/gi, 'Chrissy');
        parsedText = parsedText.replace(/\*chrissy\*/gi, 'Chrissy');
        parsedText = parsedText.replace(/\*\*chrisy\*\*/gi, 'Chrissy');
        parsedText = parsedText.replace(/\*chrisy\*/gi, 'Chrissy');
        
        // Simple markdown parser for **bold** text
        parsedText = parsedText.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        parsedText = parsedText.replace(/\n/g, '<br>');
        content.innerHTML = parsedText;

        turnDiv.appendChild(avatar);
        turnDiv.appendChild(content);
        chatLog.appendChild(turnDiv);

        // Scroll chat log to bottom
        chatLogWrapper.scrollTop = chatLogWrapper.scrollHeight;
    }

    async function sendQuery(queryText) {
        if (!queryText) return;
        
        appendMessage('user', queryText);
        userInput.value = '';
        userInput.disabled = true;
        sendButton.disabled = true;
        
        // Update input placeholder to show active processing
        userInput.placeholder = "Chrissy is thinking...";

        try {
            initAudioContext();
            
            // 1. Fetch text response first (Lightning-Fast, under 800ms!)
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: queryText })
            });
            const data = await response.json();
            
            if (data.text) {
                // Instantly render the text in the response box for the user
                appendMessage('assistant', data.text);
                
                // Keep the processing placeholder text, and indicate when the voice will speak
                userInput.placeholder = "Response sent! Voice starts in 3 seconds...";
                
                const textReceivedTime = Date.now();
                
                // 2. Concurrently fetch and synthesize the voice in the background (Non-blocking!)
                try {
                    const ttsResponse = await fetch('/api/tts', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ text: data.text })
                    });
                    const ttsData = await ttsResponse.json();
                    
                    if (ttsData.audio_url) {
                        // Calculate remaining delay to ensure exactly 3 seconds pass since text was sent
                        const elapsedTime = Date.now() - textReceivedTime;
                        const delayRemaining = Math.max(0, 3000 - elapsedTime);
                        
                        console.log("⏳ Delaying voice playback by remaining time:", delayRemaining, "ms");
                        
                        setTimeout(() => {
                            userInput.placeholder = "Chrissy is speaking...";
                            ttsAudioPlayer.src = ttsData.audio_url;
                            ttsAudioPlayer.load();
                            ttsAudioPlayer.play().catch(e => {
                                console.log("Audio play blocked or cancelled:", e);
                            });
                        }, delayRemaining);
                    }
                } catch (ttsErr) {
                    console.error("Background voice synthesis failed:", ttsErr);
                }
            } else {
                appendMessage('assistant', "⚠ Sorry, I encountered an error. Please try again.");
            }
        } catch (err) {
            console.error("Error communicating with Chrissy backend:", err);
            appendMessage('assistant', "⚠ Could not reach the server. Please verify your connection.");
        } finally {
            userInput.disabled = false;
            sendButton.disabled = false;
            resetVoiceSession();
        }
    }

    // Button Send Trigger
    sendButton.addEventListener('click', () => {
        const text = userInput.value.trim();
        if (text) sendQuery(text);
    });

    // Enter Key Send Trigger
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            const text = userInput.value.trim();
            if (text) sendQuery(text);
        }
    });

    // ----------------- NAV SECTION HANDLERS -----------------
    const navLinks = document.querySelectorAll('.nav-link');

    function setActiveNav(id) {
        navLinks.forEach(link => link.classList.remove('active'));
        const target = document.getElementById(id);
        if (target) target.classList.add('active');
    }

    // --- NEW CHAT ---
    const navNewChat = document.getElementById('nav-new-chat');
    if (navNewChat) {
        navNewChat.addEventListener('click', (e) => {
            e.preventDefault();
            // Stop any playing audio
            if (ttsAudioPlayer) {
                ttsAudioPlayer.pause();
                ttsAudioPlayer.currentTime = 0;
            }
            // Clear chat log and reset to welcome message
            chatLog.innerHTML = `
                <div class="chat-turn assistant-turn">
                    <span class="avatar-tag">🩺 Chrissy</span>
                    <p class="message-content">Hello! I am Chrissy, your local wellness and medical assistant. How can I help you today?</p>
                </div>`;
            userInput.value = '';
            userInput.placeholder = 'Ask Chrissy or describe your symptoms here...';
            resetVoiceSession();
            setActiveNav('nav-home');
        });
    }

    // --- BREATHE ---
    const navBreathe = document.getElementById('nav-breathe');
    const breatheOverlay = document.getElementById('breathe-overlay');
    const breatheCloseBtn = document.getElementById('breathe-close-btn');
    
    // Breathe Engine Variables
    const phaseInhale = document.getElementById('phase-inhale');
    const phaseHold = document.getElementById('phase-hold');
    const phaseExhale = document.getElementById('phase-exhale');
    const breatheProgressFill = document.getElementById('breathe-main-progress-fill');
    const breatheProgressThumb = document.getElementById('breathe-main-progress-thumb');
    const breatheTimerText = document.getElementById('breathe-timer-text');
    const breatheRepsText = document.getElementById('breathe-reps-text');
    const breatheStartBtn = document.getElementById('breathe-start-btn');
    const breatheSpiral = document.getElementById('breathe-spiral');
    const breatheAudioPlayer = document.getElementById('breathe-audio-player');
    const breatheAudioToggle = document.getElementById('breathe-audio-toggle');
    
    let breatheActive = false;
    let breatheTimeout;
    let progressInterval;
    let totalSecondsElapsed = 0;
    const MAX_SECONDS = 300; // 5 minutes
    const CYCLE_DURATION = 19; // 4 + 7 + 8
    let currentReps = 0;

    const chatView = document.getElementById('chat-view');
    const breatheView = document.getElementById('breathe-view');

    function resetBreatheEngine() {
        breatheActive = false;
        clearTimeout(breatheTimeout);
        clearInterval(progressInterval);
        
        // Reset Visuals
        breatheSpiral.classList.remove('spinning');
        phaseInhale.classList.remove('active');
        phaseHold.classList.remove('active');
        phaseExhale.classList.remove('active');
        
        // Remove animation body classes
        document.body.classList.remove('breathe-phase-inhaling', 'breathe-phase-holding', 'breathe-phase-exhaling');
        
        // Reset Audio
        if (breatheAudioPlayer) {
            breatheAudioPlayer.pause();
            breatheAudioPlayer.currentTime = 0;
        }
        
        // Reset Counters
        totalSecondsElapsed = 0;
        currentReps = 0;
        breatheProgressFill.style.width = '0%';
        breatheProgressThumb.style.left = '0%';
        breatheTimerText.textContent = '0:00 / 5:00';
        breatheRepsText.textContent = '0';
    }

    function runBreatheCycle() {
        if (!breatheActive || totalSecondsElapsed >= MAX_SECONDS) {
            resetBreatheEngine();
            return;
        }

        // 1. INHALE (4s)
        phaseExhale.classList.remove('active');
        phaseInhale.classList.add('active');
        document.body.classList.remove('breathe-phase-holding', 'breathe-phase-exhaling');
        document.body.classList.add('breathe-phase-inhaling');
        
        breatheTimeout = setTimeout(() => {
            if (!breatheActive) return;
            
            // 2. HOLD (7s)
            phaseInhale.classList.remove('active');
            phaseHold.classList.add('active');
            document.body.classList.remove('breathe-phase-inhaling', 'breathe-phase-exhaling');
            document.body.classList.add('breathe-phase-holding');
            
            breatheTimeout = setTimeout(() => {
                if (!breatheActive) return;
                
                // 3. EXHALE (8s)
                phaseHold.classList.remove('active');
                phaseExhale.classList.add('active');
                document.body.classList.remove('breathe-phase-inhaling', 'breathe-phase-holding');
                document.body.classList.add('breathe-phase-exhaling');
                
                breatheTimeout = setTimeout(() => {
                    if (!breatheActive) return;
                    currentReps++;
                    breatheRepsText.textContent = currentReps;
                    // Loop back
                    runBreatheCycle();
                }, 8000);
            }, 7000);
        }, 4000);
    }

    if (breatheStartBtn) {
        breatheStartBtn.addEventListener('click', () => {
            if (breatheActive) {
                resetBreatheEngine();
            } else {
                breatheActive = true;
                breatheSpiral.classList.add('spinning');
                runBreatheCycle();
                
                if (breatheAudioPlayer && breatheAudioToggle && breatheAudioToggle.checked) {
                    breatheAudioPlayer.play();
                }
                
                progressInterval = setInterval(() => {
                    if (!breatheActive) return;
                    totalSecondsElapsed++;
                    
                    const percent = (totalSecondsElapsed / MAX_SECONDS) * 100;
                    breatheProgressFill.style.width = `${percent}%`;
                    breatheProgressThumb.style.left = `${percent}%`;
                    
                    const m = Math.floor(totalSecondsElapsed / 60);
                    const s = totalSecondsElapsed % 60;
                    breatheTimerText.textContent = `${m}:${s.toString().padStart(2, '0')} / 5:00`;
                    
                    if (totalSecondsElapsed >= MAX_SECONDS) {
                        resetBreatheEngine();
                    }
                }, 1000);
            }
        });
    }
    
    if (breatheAudioToggle && breatheAudioPlayer) {
        breatheAudioToggle.addEventListener('change', () => {
            if (breatheActive) {
                if (breatheAudioToggle.checked) {
                    breatheAudioPlayer.play();
                } else {
                    breatheAudioPlayer.pause();
                }
            }
        });
    }

    if (navBreathe) {
        navBreathe.addEventListener('click', (e) => {
            e.preventDefault();
            setActiveNav('nav-breathe');
            if (ttsAudioPlayer) {
                ttsAudioPlayer.pause();
                ttsAudioPlayer.currentTime = 0;
            }
            if (chatView) chatView.style.display = 'none';
            if (consultView) consultView.style.display = 'none';
            if (breatheView) breatheView.style.display = 'flex';
        });
    }

    // Fix Home button to restore Chat view
    const navHome = document.getElementById('nav-home');
    const consultView = document.getElementById('consult-view');
    
    if (navHome) {
        navHome.addEventListener('click', (e) => {
            e.preventDefault();
            setActiveNav('nav-home');
            if (breatheView) breatheView.style.display = 'none';
            if (consultView) consultView.style.display = 'none';
            if (chatView) chatView.style.display = 'flex';
            resetBreatheEngine();
            
            const overlay = document.getElementById('breathe-overlay');
            if (overlay) overlay.remove();
            const musicOverlay = document.getElementById('music-overlay');
            if (musicOverlay) musicOverlay.style.display = 'none';
        });
    }

    if (breatheCloseBtn) {
        breatheCloseBtn.addEventListener('click', () => {
            if (breatheView) breatheView.style.display = 'none';
            if (consultView) consultView.style.display = 'none';
            if (chatView) chatView.style.display = 'flex';
            setActiveNav('nav-home');
            resetBreatheEngine();
        });
    }


    // --- CONSULT ---
    const navConsult = document.getElementById('nav-consult');
    if (navConsult) {
        navConsult.addEventListener('click', (e) => {
            e.preventDefault();
            setActiveNav('nav-consult');
            if (ttsAudioPlayer) {
                ttsAudioPlayer.pause();
                ttsAudioPlayer.currentTime = 0;
            }
            if (chatView) chatView.style.display = 'none';
            if (breatheView) breatheView.style.display = 'none';
            if (consultView) consultView.style.display = 'flex';
        });
    }


    // ----------------- MUSIC PLAYER LOGIC -----------------
    const navMusic = document.getElementById('nav-music');
    const musicOverlay = document.getElementById('music-overlay');
    const musicCloseBtn = document.getElementById('music-close-btn');
    const bgMusicPlayer = document.getElementById('bg-music-player');
    
    // UI Elements
    const btnPlayPause = document.getElementById('music-btn-playpause');
    const btnRepeat = document.getElementById('music-btn-repeat');
    const iconPlay = document.getElementById('icon-play');
    const iconPause = document.getElementById('icon-pause');
    const btnPrev = document.getElementById('music-btn-prev');
    const btnNext = document.getElementById('music-btn-next');
    const progressFill = document.getElementById('music-progress-fill');
    const progressThumb = document.getElementById('music-progress-thumb');
    const progressWrapper = document.getElementById('music-progress-wrapper');
    const timeCurrent = document.getElementById('music-time-current');
    const timeTotal = document.getElementById('music-time-total');
    const titleEl = document.getElementById('music-title');
    const subtitleEl = document.getElementById('music-subtitle');
    
    // Playlist (Public Domain / CC0 / Royalty-Free Lo-Fi ambient tracks)
    const playlist = [
        { title: "AMBIENT NEURAL WAVES", artist: "Chrissy Soundscapes", url: "https://cdn.pixabay.com/download/audio/2022/05/27/audio_1808fbf07a.mp3?filename=lofi-study-112191.mp3" },
        { title: "DEEP FOCUS FREQUENCIES", artist: "Chrissy Soundscapes", url: "https://actions.google.com/sounds/v1/weather/rain_heavy_loud.ogg" },
        { title: "CALMING SYNAPSES", artist: "Chrissy Soundscapes", url: "https://actions.google.com/sounds/v1/water/waves_crashing_on_rock_beach.ogg" }
    ];
    let currentTrackIndex = 0;
    
    function loadTrack(index) {
        const track = playlist[index];
        titleEl.textContent = track.title;
        subtitleEl.textContent = track.artist;
        bgMusicPlayer.src = track.url;
        bgMusicPlayer.load();
    }
    
    // Initial load
    if (bgMusicPlayer) {
        loadTrack(currentTrackIndex);
        bgMusicPlayer.volume = 0.8; // Default volume
    }

    // Toggle Music Overlay via Nav
    if (navMusic) {
        navMusic.addEventListener('click', (e) => {
            e.preventDefault();
            setActiveNav('nav-music');
            if (musicOverlay) {
                musicOverlay.style.display = 'block';
            }
        });
    }

    // Close Button
    if (musicCloseBtn) {
        musicCloseBtn.addEventListener('click', () => {
            if (musicOverlay) musicOverlay.style.display = 'none';
            setActiveNav('nav-home');
        });
    }

    // Play/Pause Toggle
    if (btnPlayPause) {
        btnPlayPause.addEventListener('click', () => {
            if (bgMusicPlayer.paused) {
                bgMusicPlayer.play();
                iconPlay.style.display = 'none';
                iconPause.style.display = 'block';
            } else {
                bgMusicPlayer.pause();
                iconPlay.style.display = 'block';
                iconPause.style.display = 'none';
            }
        });
    }

    // Repeat Toggle
    if (btnRepeat) {
        btnRepeat.addEventListener('click', () => {
            if (bgMusicPlayer.loop) {
                bgMusicPlayer.loop = false;
                btnRepeat.classList.remove('active');
            } else {
                bgMusicPlayer.loop = true;
                btnRepeat.classList.add('active');
            }
        });
    }

    // Next / Prev
    if (btnNext) {
        btnNext.addEventListener('click', () => {
            currentTrackIndex = (currentTrackIndex + 1) % playlist.length;
            loadTrack(currentTrackIndex);
            bgMusicPlayer.play();
            iconPlay.style.display = 'none';
            iconPause.style.display = 'block';
        });
    }
    if (btnPrev) {
        btnPrev.addEventListener('click', () => {
            currentTrackIndex = (currentTrackIndex - 1 + playlist.length) % playlist.length;
            loadTrack(currentTrackIndex);
            bgMusicPlayer.play();
            iconPlay.style.display = 'none';
            iconPause.style.display = 'block';
        });
    }

    // Auto-play next track when ended
    if (bgMusicPlayer) {
        bgMusicPlayer.addEventListener('ended', () => {
            btnNext.click();
        });
    }

    // Progress Bar Updates
    function formatTime(seconds) {
        if (isNaN(seconds)) return "00:00";
        const m = Math.floor(seconds / 60);
        const s = Math.floor(seconds % 60);
        return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
    }

    if (bgMusicPlayer) {
        bgMusicPlayer.addEventListener('timeupdate', () => {
            if (!bgMusicPlayer.duration) return;
            const percent = (bgMusicPlayer.currentTime / bgMusicPlayer.duration) * 100;
            progressFill.style.width = `${percent}%`;
            progressThumb.style.left = `${percent}%`;
            timeCurrent.textContent = formatTime(bgMusicPlayer.currentTime);
        });

        bgMusicPlayer.addEventListener('loadedmetadata', () => {
            timeTotal.textContent = formatTime(bgMusicPlayer.duration);
        });

        // Click to seek
        if (progressWrapper) {
            progressWrapper.addEventListener('click', (e) => {
                const rect = progressWrapper.getBoundingClientRect();
                const pos = (e.clientX - rect.left) / rect.width;
                bgMusicPlayer.currentTime = pos * bgMusicPlayer.duration;
            });
        }
    }

    // Volume Control
    const volWrapper = document.getElementById('music-volume-wrapper');
    const volFill = document.getElementById('music-volume-fill');
    const volThumb = document.getElementById('music-volume-thumb');
    
    if (volWrapper && bgMusicPlayer) {
        volWrapper.addEventListener('click', (e) => {
            const rect = volWrapper.getBoundingClientRect();
            let pos = (e.clientX - rect.left) / rect.width;
            pos = Math.max(0, Math.min(1, pos));
            bgMusicPlayer.volume = pos;
            volFill.style.width = `${pos * 100}%`;
            volThumb.style.left = `${pos * 100}%`;
        });
    }

    // --- LOGIN MODAL LOGIC ---
    const profileAvatarBtn = document.getElementById('profile-avatar-btn');
    const loginModalOverlay = document.getElementById('login-modal-overlay');
    const loginCloseBtn = document.getElementById('login-close-btn');
    
    // Forms
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const forgotForm = document.getElementById('forgot-form');
    const resetForm = document.getElementById('reset-form');

    // Links
    const showRegisterLink = document.getElementById('show-register-link');
    const showForgotLink = document.getElementById('show-forgot-link');
    const backToLoginLink = document.getElementById('back-to-login-from-forgot');

    let currentAuthEmail = "";

    function showForm(formToShow) {
        if(loginForm) loginForm.style.display = 'none';
        if(registerForm) registerForm.style.display = 'none';
        if(forgotForm) forgotForm.style.display = 'none';
        if(resetForm) resetForm.style.display = 'none';
        formToShow.style.display = 'flex';
    }

    if (profileAvatarBtn && loginModalOverlay) {
        profileAvatarBtn.addEventListener('click', () => {
            loginModalOverlay.style.display = 'flex';
            showForm(loginForm);
        });
    }

    if (loginCloseBtn && loginModalOverlay) {
        loginCloseBtn.addEventListener('click', () => {
            loginModalOverlay.style.display = 'none';
        });
    }

    if (showForgotLink) {
        showForgotLink.addEventListener('click', (e) => {
            e.preventDefault();
            showForm(forgotForm);
        });
    }

    if (backToLoginLink) {
        backToLoginLink.addEventListener('click', (e) => {
            e.preventDefault();
            showForm(loginForm);
        });
    }

    if (showRegisterLink) {
        showRegisterLink.addEventListener('click', (e) => {
            e.preventDefault();
            showForm(registerForm);
        });
    }
    
    const backToLoginFromReg = document.getElementById('back-to-login-from-reg');
    if (backToLoginFromReg) {
        backToLoginFromReg.addEventListener('click', (e) => {
            e.preventDefault();
            showForm(loginForm);
        });
    }

    if (registerForm) {
        registerForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const first_name = document.getElementById('reg-firstname').value;
            const last_name = document.getElementById('reg-lastname').value;
            const phone = document.getElementById('reg-phone').value;
            const dob = document.getElementById('reg-dob').value;
            const address = document.getElementById('reg-address').value;
            const city = document.getElementById('reg-city').value;
            const email = document.getElementById('reg-email').value;
            const password = document.getElementById('reg-password').value;
            
            try {
                const res = await fetch('/api/register', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        first_name, last_name, phone, dob, address, city, email, password
                    })
                });
                const data = await res.json();
                if (data.success) {
                    alert("Account created successfully! Please log in.");
                    registerForm.reset();
                    showForm(loginForm);
                } else {
                    alert(data.error || "Registration failed.");
                }
            } catch (err) {
                alert("Network error.");
            }
        });
    }

    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const email = document.getElementById('login-email').value;
            const password = document.getElementById('login-password').value;
            try {
                const res = await fetch('/api/login', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({email, password})
                });
                const data = await res.json();
                if (data.success) {
                    alert("Login successful! Welcome back.");
                    if (loginModalOverlay) loginModalOverlay.style.display = 'none';
                    loginForm.reset();
                } else {
                    alert(data.error || "Login failed.");
                }
            } catch (err) {
                alert("Network error.");
            }
        });
    }

    if (forgotForm) {
        forgotForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const email = document.getElementById('forgot-email').value;
            currentAuthEmail = email;
            try {
                const res = await fetch('/api/forgot-password', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({email})
                });
                const data = await res.json();
                if (data.success) {
                    alert("If the email exists, an OTP has been sent. Check the server console.");
                    showForm(resetForm);
                } else {
                    alert(data.error || "Failed to request OTP.");
                }
            } catch (err) {
                alert("Network error.");
            }
        });
    }

    if (resetForm) {
        resetForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const otp = document.getElementById('reset-otp').value;
            const newPassword = document.getElementById('reset-new-password').value;
            try {
                const res = await fetch('/api/reset-password', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({email: currentAuthEmail, otp, new_password: newPassword})
                });
                const data = await res.json();
                if (data.success) {
                    alert("Password reset successfully! Please log in.");
                    showForm(loginForm);
                    resetForm.reset();
                } else {
                    alert(data.error || "Reset failed.");
                }
            } catch (err) {
                alert("Network error.");
            }
        });
    }

});
