import re
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QProgressBar, QPushButton, QSizePolicy, QComboBox
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QThread
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
import requests
from ui.styles import get_theme_colors
from ui.spinner import SpinnerWidget

class ThumbnailFetcher(QThread):
    finished = pyqtSignal(QPixmap)
    
    def __init__(self, url):
        super().__init__()
        self.url = url
        
    def run(self):
        try:
            response = requests.get(self.url, timeout=5)
            if response.status_code == 200:
                pixmap = QPixmap()
                pixmap.loadFromData(response.content)
                self.finished.emit(pixmap)
        except:
            pass


class QueueMetadataEnricher(QThread):
    metadata_ready = pyqtSignal(dict)

    def __init__(self, url: str):
        super().__init__()
        self.url = url

    def run(self):
        try:
            from core.downloader import clean_media_url, detect_platform_name
            import requests
            u = clean_media_url(str(self.url).strip())
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            
            # 1. Spotify
            if "spotify.com" in u:
                from core.preview import fetch_spotify_metadata
                sp = fetch_spotify_metadata(u)
                if sp:
                    self.metadata_ready.emit(sp)
                    return

            # 2. YouTube
            if "youtube.com" in u or "youtu.be" in u:
                try:
                    r = requests.get(f"https://www.youtube.com/oembed?url={u}&format=json", headers=headers, timeout=4)
                    if r.status_code == 200:
                        d = r.json()
                        self.metadata_ready.emit({
                            'title': d.get('title'),
                            'uploader': d.get('author_name'),
                            'thumbnail': d.get('thumbnail_url'),
                            'platform': 'YouTube'
                        })
                        return
                except Exception:
                    pass

            # 3. SoundCloud
            if "soundcloud.com" in u:
                try:
                    r = requests.get(f"https://soundcloud.com/oembed?url={u}&format=json", headers=headers, timeout=4)
                    if r.status_code == 200:
                        d = r.json()
                        self.metadata_ready.emit({
                            'title': d.get('title'),
                            'uploader': d.get('author_name'),
                            'thumbnail': d.get('thumbnail_url'),
                            'platform': 'SoundCloud'
                        })
                        return
                except Exception:
                    pass

            # 4. Universal preview fallback
            from core.preview import get_video_preview
            info = get_video_preview(u)
            if info:
                self.metadata_ready.emit(info)
        except Exception:
            pass


class QueueItemWidget(QWidget):
    remove_requested = pyqtSignal(object)  # Emits self when X is clicked

    @property
    def format_type(self) -> str:
        return self.item_data.get('format', 'Audio')

    def __init__(self, item_data, settings=None, parent=None, theme_name="green"):
        super().__init__(parent)
        self.item_data = item_data
        self.settings = settings
        self.theme_colors = get_theme_colors(theme_name)
        self.status_state = "Pending"
        self.is_retry = False
        self.fetcher = None
        self.enricher = None
        
        self.setObjectName("QueueItemCard")
        self.setMinimumHeight(110)
        self.setMaximumHeight(130)
        
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 8, 10, 8)
        main_layout.setSpacing(15)
        
        self.thumbnail_label = QLabel()
        self.thumbnail_label.setFixedSize(100, 60)
        self.thumbnail_label.setStyleSheet("background-color: #0b120d; border-radius: 0px;")
        self.thumbnail_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.btn_load_preview = QPushButton("Preview")
        self.btn_load_preview.setFixedSize(80, 24)
        self.btn_load_preview.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_load_preview.setStyleSheet("""
            QPushButton {
                background: rgba(11, 18, 13, 0.9);
                color: #cbd5cc;
                border: 1px solid #aab7aa;
                border-radius: 0px;
                font-weight: bold;
                font-size: 11px;
                padding: 2px 0px;
            }
            QPushButton:hover {
                background: #354a38;
                color: #cbd5cc;
                border: 1px solid #cbd5cc;
            }
        """)
        
        # Overlay button inside thumbnail
        self.btn_load_preview.setParent(self.thumbnail_label)
        self.btn_load_preview.move(10, 18) # Center it manually in the 100x60 box
        self.btn_load_preview.clicked.connect(self._on_load_preview)
        
        main_layout.addWidget(self.thumbnail_label)
        
        details_layout = QVBoxLayout()
        details_layout.setSpacing(5)
        
        self.title_label = QLabel(item_data.get('title', 'Unknown Title'))
        self.title_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #cbd5cc;")
        self.title_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.title_label.setMinimumWidth(50)
        self.title_label.setWordWrap(False)
        
        platform = item_data.get('platform')
        if not platform:
            from core.downloader import detect_platform_name
            orig_u = item_data.get('original_url') or item_data.get('url', '')
            platform = detect_platform_name(orig_u)
        
        duration = item_data.get('duration')
        dur_str = ""
        if duration:
            try:
                dur = int(duration)
                if dur >= 3600:
                    dur_str = f" • {dur // 3600}:{dur % 3600 // 60:02d}:{dur % 60:02d}"
                else:
                    dur_str = f" • {dur // 60}:{dur % 60:02d}"
            except Exception:
                dur_str = f" • {duration}"
                
        # Include author/channel
        author = item_data.get('uploader') or item_data.get('channel') or item_data.get('artist') or "Unknown Author"
        self.subtitle_label = QLabel(f"{platform}{dur_str} • {author}")
        self.subtitle_label.setStyleSheet("color: #aab7aa; font-size: 12px;")
        self.subtitle_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.subtitle_label.setMinimumWidth(50)
        
        self.status_label = QLabel("Pending")
        self.status_label.setStyleSheet("color: #cbd5cc; font-size: 12px;")
        self.status_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.status_label.setMinimumWidth(50)
        self.processing_spinner = SpinnerWidget(self, size=18)
        self.processing_spinner.set_theme(theme_name)
        self.processing_spinner.hide()
        self._processing = False
        status_row = QHBoxLayout()
        status_row.setSpacing(6)
        status_row.addWidget(self.processing_spinner)
        status_row.addWidget(self.status_label, 1)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #080d09;
                border: none;
                border-radius: 0px;
            }
            QProgressBar::chunk {
                background-color: #65c77e;
                border-radius: 0px;
            }
        """)
        self.progress_bar.hide()
        
        details_layout.addWidget(self.title_label)
        details_layout.addWidget(self.subtitle_label)
        details_layout.addLayout(status_row)
        details_layout.addWidget(self.progress_bar)
        details_layout.addStretch()
        
        main_layout.addLayout(details_layout, 1)
        
        controls_layout = QVBoxLayout()
        controls_layout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        controls_layout.setSpacing(5)
        
        btn_top_row = QHBoxLayout()
        btn_top_row.addStretch()
        self.btn_remove = QPushButton()
        self.btn_remove.setToolTip("Remove this item from the queue (downloaded files are kept)")
        self.btn_remove.setAccessibleName("Remove item from queue")
        self.btn_remove.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_remove.setFixedSize(26, 26)
        remove_icon = QPixmap(16, 16)
        remove_icon.fill(Qt.GlobalColor.transparent)
        painter = QPainter(remove_icon)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#ffe0db"), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(4, 4, 12, 12)
        painter.drawLine(12, 4, 4, 12)
        painter.end()
        self.btn_remove.setIcon(QIcon(remove_icon))
        self.btn_remove.setIconSize(QSize(16, 16))
        self.btn_remove.setStyleSheet("""
            QPushButton {
                background-color: #1b1010;
                color: #e3aaa3;
                border: 1px solid #70413d;
                border-radius: 0px;
            }
            QPushButton:hover {
                background-color: #422121;
                color: #ffe0db;
                border-color: #d98f86;
            }
            QPushButton:disabled {
                background-color: #0b120d;
                color: #59675a;
                border-color: #202c22;
            }
        """)
        self.btn_remove.clicked.connect(self._on_remove)
        btn_top_row.addWidget(self.btn_remove)
        controls_layout.addLayout(btn_top_row)
        
        # Category: Audio or Video
        media_category = item_data.get('media_type_category')
        if not media_category:
            if "video" in str(item_data.get('media_type', '')).lower():
                media_category = "Video"
            else:
                media_category = "Audio"
                
        formats_from_preview = item_data.get('formats_available', [])
        
        self.format_combo = QComboBox()
        self.format_combo.setFixedWidth(145)
        self.format_combo.setFixedHeight(28)
        self.format_combo.setMaxVisibleItems(8)
        
        if media_category == "Audio":
            default_audio = ["Audio (Best)", "Audio (MP3)", "Audio (FLAC)", "Audio (M4A)", "Audio (Opus)", "Audio (Ogg)", "Audio (WAV)", "Audio (Original)"]
            available = [f for f in formats_from_preview if f.startswith("Audio")] if formats_from_preview else []
            for f in default_audio:
                if f not in available:
                    available.append(f)
            self.format_combo.addItems(available)
            current_fmt = item_data.get('media_type', 'Audio (Best)')
            if current_fmt in available:
                self.format_combo.setCurrentText(current_fmt)
            else:
                self.format_combo.setCurrentText("Audio (Best)")
                self.item_data['media_type'] = "Audio (Best)"
        else:
            default_video = ["Video (Best)", "Video (H.264)", "Video (H.265)"]
            available = [f for f in formats_from_preview if f.startswith("Video")] if formats_from_preview else []
            for f in default_video:
                if f not in available:
                    available.append(f)
            self.format_combo.addItems(available)
            current_fmt = item_data.get('media_type', 'Video (Best)')
            if current_fmt in available:
                self.format_combo.setCurrentText(current_fmt)
            else:
                self.format_combo.setCurrentText("Video (Best)")
                self.item_data['media_type'] = "Video (Best)"
                
        self.format_combo.currentTextChanged.connect(self._on_format_changed)
        controls_layout.addWidget(self.format_combo)

        # Per-item Subtitle / Lyrics Language Dropdown
        self.subs_combo = QComboBox()
        self.subs_combo.setFixedWidth(145)
        self.subs_combo.setFixedHeight(28)
        self.subs_combo.setMaxVisibleItems(6)
        self._populate_subs_combo()
        self.subs_combo.currentIndexChanged.connect(self._on_subs_changed)
        controls_layout.addWidget(self.subs_combo)
        
        main_layout.addLayout(controls_layout)

        # Store thumbnail URL if available, but do not automatically download image
        thumb_url = item_data.get('thumbnail')
        if not thumb_url:
            raw_u = item_data.get('url', '')
            if 'youtube.com' in raw_u or 'youtu.be' in raw_u:
                match = re.search(r'(?:v=|\/)([0-9A-Za-z_-]{11})', raw_u)
                if match:
                    thumb_url = f"https://img.youtube.com/vi/{match.group(1)}/mqdefault.jpg"
                    item_data['thumbnail'] = thumb_url

        # Check if preview thumbnail was already pre-rendered
        pre_pixmap = item_data.get('thumbnail_pixmap')
        if pre_pixmap and hasattr(pre_pixmap, 'isNull') and not pre_pixmap.isNull():
            self.set_thumbnail(pre_pixmap)
        else:
            self.btn_load_preview.show()

        # Automatic background metadata resolution if title/artist is missing or raw URL
        cur_t = str(item_data.get('title', '')).strip()
        needs_enrich = (
            not cur_t
            or cur_t.startswith("http://")
            or cur_t.startswith("https://")
            or "Fetching" in cur_t
            or cur_t in ("Unknown Title", "None")
        )
        if needs_enrich:
            self.enricher = QueueMetadataEnricher(item_data.get('url', ''))
            self.enricher.metadata_ready.connect(self._on_metadata_enriched)
            self.enricher.start()

    def _on_metadata_enriched(self, data: dict):
        if not data:
            if getattr(self, '_pending_preview_load', False):
                self.btn_load_preview.setEnabled(True)
                self.btn_load_preview.setText("Preview")
            return
        t = data.get('title')
        if t and not str(t).startswith('http'):
            self.item_data['title'] = t
            self.title_label.setText(t)
        
        uploader = data.get('uploader') or data.get('channel') or data.get('artist')
        if uploader:
            self.item_data['uploader'] = uploader
        
        dur = data.get('duration')
        if dur:
            self.item_data['duration'] = dur
        
        from core.downloader import detect_platform_name
        p = data.get('platform') or detect_platform_name(self.item_data.get('original_url') or self.item_data.get('url', ''))
        dur_val = self.item_data.get('duration')
        dur_str = ""
        if dur_val:
            try:
                s = int(dur_val)
                if s >= 3600:
                    dur_str = f" • {s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"
                else:
                    dur_str = f" • {s // 60}:{s % 60:02d}"
            except Exception:
                pass
        auth = self.item_data.get('uploader') or self.item_data.get('channel') or self.item_data.get('artist') or "Unknown Author"
        self.subtitle_label.setText(f"{p}{dur_str} • {auth}")

        thumb = data.get('thumbnail')
        if thumb:
            self.item_data['thumbnail'] = thumb
            if getattr(self, '_pending_preview_load', False) and not getattr(self, '_thumb_loaded', False):
                self._load_thumbnail(thumb)

    def _populate_subs_combo(self):
        cur_fmt = self.format_combo.currentText() if hasattr(self, 'format_combo') else str(self.item_data.get('media_type', ''))
        media_category = self.item_data.get('media_type_category')
        if "video" in cur_fmt.lower():
            is_audio = False
        elif "audio" in cur_fmt.lower():
            is_audio = True
        else:
            is_audio = (media_category != "Video")
        
        if self.settings:
            is_enabled = self.settings.get('download_audio_lyrics', False) if is_audio else self.settings.get('download_subtitles', False)
            global_lang = self.settings.get('lyrics_langs', 'orig') if is_audio else self.settings.get('subtitles_langs', 'orig')
        else:
            is_enabled = False
            global_lang = 'orig'

        self.subs_combo.blockSignals(True)
        self.subs_combo.clear()

        if not is_enabled:
            label = "Lyrics: Off" if is_audio else "Subs: Off"
            self.subs_combo.addItem(label, "None")
            self.subs_combo.setEnabled(False)
            self.subs_combo.setToolTip("Subtitles/Lyrics disabled in Settings")
            self.item_data['specific_subs'] = 'None'
            self.subs_combo.blockSignals(False)
            return

        self.subs_combo.setEnabled(True)
        self.subs_combo.setToolTip("Select Subtitle / Lyrics language for this item")
        prefix = "Lyrics" if is_audio else "Subs"

        self.subs_combo.addItem(f"{prefix}: None", "None")
        self.subs_combo.addItem(f"{prefix}: Original", "orig")
        self.subs_combo.addItem(f"{prefix}: All", "all")

        available_subs = self.item_data.get('subtitles_available', [])
        for sub in available_subs:
            self.subs_combo.addItem(f"{prefix}: {sub}", sub)

        for code in ["en", "ru", "uk"]:
            if not any(code in s for s in available_subs):
                self.subs_combo.addItem(f"{prefix}: {code}", code)

        cur_specific = self.item_data.get('specific_subs')
        if cur_specific:
            idx = self.subs_combo.findData(cur_specific)
            if idx >= 0:
                self.subs_combo.setCurrentIndex(idx)
            else:
                self.subs_combo.setCurrentIndex(1)
        else:
            idx = self.subs_combo.findData(global_lang)
            if idx >= 0:
                self.subs_combo.setCurrentIndex(idx)
            else:
                self.subs_combo.setCurrentIndex(1)
            self.item_data['specific_subs'] = self.subs_combo.currentData()

        self.subs_combo.blockSignals(False)

    def _on_subs_changed(self, idx):
        self.item_data['specific_subs'] = self.subs_combo.currentData()

    def set_media_category(self, new_category: str):
        self.item_data['media_type_category'] = new_category
        self.format_combo.blockSignals(True)
        self.format_combo.clear()
        if new_category == "Video":
            items = ["Video (Best)", "Video (H.264)", "Video (H.265)"]
            self.format_combo.addItems(items)
            self.format_combo.setCurrentText("Video (Best)")
            self.item_data['media_type'] = "Video (Best)"
        else:
            items = ["Audio (Best)", "Audio (MP3)", "Audio (FLAC)", "Audio (M4A)", "Audio (Opus)", "Audio (Ogg)", "Audio (WAV)", "Audio (Original)"]
            self.format_combo.addItems(items)
            self.format_combo.setCurrentText("Audio (Best)")
            self.item_data['media_type'] = "Audio (Best)"
        self.format_combo.blockSignals(False)
        self._populate_subs_combo()

    def _on_format_changed(self, text):
        self.item_data['media_type'] = text
        if "video" in text.lower():
            self.item_data['media_type_category'] = "Video"
        else:
            self.item_data['media_type_category'] = "Audio"
        self._populate_subs_combo()
        
    def _on_load_preview(self):
        thumb_url = self.item_data.get('thumbnail')
        url = self.item_data.get('url', '')
        
        # Fallback for YouTube thumbnails if yt-dlp didn't provide one
        if not thumb_url and ('youtube.com' in url or 'youtu.be' in url):
            import re
            match = re.search(r'(?:v=|\/)([0-9A-Za-z_-]{11})', url)
            if match:
                video_id = match.group(1)
                thumb_url = f"https://img.youtube.com/vi/{video_id}/mqdefault.jpg"
                self.item_data['thumbnail'] = thumb_url
                
        if thumb_url:
            self.btn_load_preview.hide()
            self._load_thumbnail(thumb_url)
        else:
            self.btn_load_preview.setEnabled(False)
            self.btn_load_preview.setText("Loading...")
            self._pending_preview_load = True
            if not hasattr(self, 'enricher') or not self.enricher or not self.enricher.isRunning():
                self.enricher = QueueMetadataEnricher(url)
                self.enricher.metadata_ready.connect(self._on_metadata_enriched)
                self.enricher.start()

    def _load_thumbnail(self, url):
        self.fetcher = ThumbnailFetcher(url)
        self.fetcher.finished.connect(self.set_thumbnail)
        self.fetcher.start()

    def set_thumbnail(self, pixmap):
        if not pixmap.isNull():
            self._thumb_loaded = True
            scaled = pixmap.scaled(
                self.thumbnail_label.width(), 
                self.thumbnail_label.height(), 
                Qt.AspectRatioMode.KeepAspectRatioByExpanding, 
                Qt.TransformationMode.SmoothTransformation
            )
            self.thumbnail_label.setPixmap(scaled)
            self.btn_load_preview.hide()
        else:
            self.btn_load_preview.setEnabled(True)
            self.btn_load_preview.setText("Preview")
            self.btn_load_preview.show()

    def _on_remove(self):
        if self.status_state not in ["Downloading", "Retrying"]:
            self.remove_requested.emit(self)

    def set_status(self, text, state="Pending"):
        self._processing = False
        self.processing_spinner.hide()
        self.status_state = state
        self.status_label.setText(text)
        
        if state in ["Downloading", "Retrying"]:
            self.progress_bar.show()
            self.btn_remove.setEnabled(False)
            if state == "Retrying" or getattr(self, "is_retry", False):
                self.status_label.setStyleSheet("color: #d9b66d; font-size: 12px; font-weight: 500;") # Yellow/Amber
            else:
                self.status_label.setStyleSheet(f"color: {self.theme_colors['accent']}; font-size: 12px;")
        elif state in ["Success", "Error"]:
            self.progress_bar.hide()
            self.btn_remove.setEnabled(True)
            if state == "Success":
                self.status_label.setStyleSheet(
                    f"color: {self.theme_colors['accent_fill']}; font-size: 12px; font-weight: 500;"
                )
            else:
                self.status_label.setStyleSheet("color: #d98f86; font-size: 12px; font-weight: 500;") # Red
        elif state == "Unavailable":
            self.progress_bar.hide()
            self.btn_remove.setEnabled(True)
            self.status_label.setStyleSheet(
                f"color: {self.theme_colors['text_secondary']}; font-size: 12px; font-weight: 500;"
            )
        elif state == "Pending":
            self.progress_bar.hide()
            self.btn_remove.setEnabled(True)
            if getattr(self, "is_retry", False):
                self.status_label.setStyleSheet("color: #d9b66d; font-size: 12px; font-weight: 500;")
            else:
                self.status_label.setStyleSheet("color: #cbd5cc; font-size: 12px;")

    def set_processing(self, text):
        self.set_status(text, "Downloading")
        self._processing = True
        self.progress_bar.hide()
        self.processing_spinner.show()

    def set_theme(self, theme_name):
        self.theme_colors = get_theme_colors(theme_name)
        self.processing_spinner.set_theme(theme_name)
        if self._processing:
            self.set_processing(self.status_label.text())
        else:
            self.set_status(self.status_label.text(), self.status_state)

    def update_progress(self, percent, speed_clean, eta_clean):
        self._processing = False
        self.processing_spinner.hide()
        try:
            val = int(float(percent))
            self.progress_bar.setValue(val)
        except (ValueError, TypeError):
            val = 0
        if not self.progress_bar.isVisible():
            self.progress_bar.show()
        prefix = "Retrying... " if getattr(self, 'is_retry', False) else "Downloading... "
        self.status_label.setText(f"{prefix}{percent}% | {speed_clean} | ETA: {eta_clean}")
        if getattr(self, 'is_retry', False):
            self.status_label.setStyleSheet("color: #d9b66d; font-size: 12px; font-weight: 500;")
        else:
            self.status_label.setStyleSheet(f"color: {self.theme_colors['accent']}; font-size: 12px;")
