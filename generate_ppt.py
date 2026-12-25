import os
import shutil
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

def create_presentation():
    prs = Presentation()
    
    # Configure 16:9 Widescreen slides (13.33 x 7.5 inches)
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    # 6 is the layout for a completely blank slide
    blank_layout = prs.slide_layouts[6]
    
    # Color Palette definitions
    SLATE_900 = RGBColor(15, 23, 42)      # Dark Background
    SLATE_800 = RGBColor(30, 41, 59)      # Slate Card (Dark Theme)
    SLATE_700 = RGBColor(51, 65, 85)      # Slate Text Muted
    SLATE_50 = RGBColor(248, 250, 252)    # Light Background
    SLATE_100 = RGBColor(241, 245, 249)   # Light Card Accent
    
    INDIGO_900 = RGBColor(30, 27, 75)     # Deep Indigo
    INDIGO_800 = RGBColor(49, 46, 129)    # Deep Indigo Card
    INDIGO_600 = RGBColor(79, 70, 229)    # Indigo Accent
    
    CYAN_500 = RGBColor(14, 165, 233)     # Bright Cyan Highlight
    EMERALD_500 = RGBColor(16, 185, 129)  # Success Green Highlight
    ROSE_500 = RGBColor(244, 63, 94)      # Warning Red Highlight
    AMBER_500 = RGBColor(245, 158, 11)     # Warning Amber Highlight
    
    WHITE = RGBColor(255, 255, 255)
    NAVY = RGBColor(26, 43, 76)
    
    # Copy user uploaded screenshot from brain directory to local workspace
    src_img = r"C:\Users\sachd\.gemini\antigravity-ide\brain\8ed103ce-dbaf-4b4c-89a1-fe122c961de4\media__1783272978583.png"
    dest_img = "migration_ui.png"
    if os.path.exists(src_img):
        try:
            shutil.copy(src_img, dest_img)
            print("Copied user interface screenshot to migration_ui.png")
        except Exception as e:
            print(f"Failed to copy screenshot: {e}")

    # Helper: Set slide background rectangle
    def set_background(slide, color):
        rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, prs.slide_height)
        rect.fill.solid()
        rect.fill.fore_color.rgb = color
        rect.line.fill.background()
        # Send background to back
        slide.shapes._spTree.remove(rect._element)
        slide.shapes._spTree.insert(2, rect._element)
        return rect

    # Helper: Draw a stylized text card with container
    def add_card(slide, left, top, width, height, bg_color, border_color, title_text, title_color, bullet_points, bullet_color):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = bg_color
        card.line.color.rgb = border_color
        card.line.width = Pt(1.5)
        
        tf = card.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0.25)
        tf.margin_right = Inches(0.25)
        tf.margin_top = Inches(0.2)
        tf.margin_bottom = Inches(0.2)
        
        # Add Card Title
        p_title = tf.paragraphs[0]
        p_title.text = title_text
        p_title.font.name = "Inter"
        p_title.font.size = Pt(16)
        p_title.font.bold = True
        p_title.font.color.rgb = title_color
        p_title.space_after = Pt(8)
        
        # Add Bullets
        for idx, bp in enumerate(bullet_points):
            p_bp = tf.add_paragraph()
            p_bp.text = bp
            p_bp.font.name = "Calibri"
            p_bp.font.size = Pt(12)
            p_bp.space_after = Pt(4)
            p_bp.level = 0
            
            # Format inline bold text if starting with double asterisks
            if "**" in bp:
                parts = bp.split("**")
                p_bp.text = "" # Reset
                for part_idx, part in enumerate(parts):
                    run = p_bp.add_run()
                    run.text = part
                    run.font.name = "Calibri"
                    run.font.size = Pt(12)
                    if part_idx % 2 == 1:
                        run.font.bold = True
                        run.font.color.rgb = title_color
                    else:
                        run.font.color.rgb = bullet_color
            else:
                p_bp.font.color.rgb = bullet_color

    # Helper: Slide header and footer text
    def add_slide_decorations(slide, title_text, text_color, accent_color, slide_num):
        # Top accent bar
        top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, Inches(0.15))
        top_bar.fill.solid()
        top_bar.fill.fore_color.rgb = accent_color
        top_bar.line.fill.background()
        
        # Header Text Box
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.8))
        tf = title_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title_text
        p.font.name = "Inter"
        p.font.size = Pt(32)
        p.font.bold = True
        p.font.color.rgb = text_color
        
        # Footer & Page Number
        footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(6.9), Inches(11.7), Inches(0.4))
        tf_f = footer_box.text_frame
        p_f = tf_f.paragraphs[0]
        p_f.text = f"Agentic Brownfield Environment & AI Migration  |  Slide {slide_num}"
        p_f.alignment = PP_ALIGN.RIGHT
        p_f.font.name = "Inter"
        p_f.font.size = Pt(9)
        p_f.font.color.rgb = SLATE_700 if text_color == NAVY else WHITE

    # ==================== SLIDE 1: TITLE SLIDE (DARK THEME) ====================
    slide1 = prs.slides.add_slide(blank_layout)
    set_background(slide1, SLATE_900)
    
    # Left accent gradient bar shape
    line_cyan = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(2.0), Inches(0.08), Inches(3.6))
    line_cyan.fill.solid()
    line_cyan.fill.fore_color.rgb = CYAN_500
    line_cyan.line.fill.background()
    
    title_box = slide1.shapes.add_textbox(Inches(1.2), Inches(1.8), Inches(11.0), Inches(2.0))
    tf1 = title_box.text_frame
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    p1.text = "Agentic Brownfield Development Environment\n& AI Code Migration Agent"
    p1.font.name = "Inter"
    p1.font.size = Pt(38)
    p1.font.bold = True
    p1.font.color.rgb = WHITE
    p1.space_after = Pt(8)
    
    sub_box = slide1.shapes.add_textbox(Inches(1.2), Inches(4.0), Inches(11.0), Inches(1.8))
    tf_sub = sub_box.text_frame
    tf_sub.word_wrap = True
    p_sub = tf_sub.paragraphs[0]
    p_sub.text = "A Secure, Decoupled Web-Based IDE and Multi-Pass Staged Code Transformation Pipeline"
    p_sub.font.name = "Inter"
    p_sub.font.size = Pt(18)
    p_sub.font.color.rgb = CYAN_500
    p_sub.space_after = Pt(24)
    
    p_pres = tf_sub.add_paragraph()
    p_pres.text = "Final Academic Faculty Project Demonstration  |  Developer: Kabeer-Sachdev"
    p_pres.font.name = "Inter"
    p_pres.font.size = Pt(14)
    p_pres.font.bold = True
    p_pres.font.color.rgb = WHITE

    notes_1 = ("Welcome, respected members of the evaluation committee and faculty, to my final project demonstration. "
               "Today, I am presenting the Agentic Brownfield Development Environment and AI Code Migration Agent. "
               "This project solves a major issue in software engineering: maintaining and safely modernizing existing legacy codebases. "
               "The platform operates in two distinct modes: a secure web-based Brownfield IDE designed to parse, search, and analyze change impact, "
               "and an automated, multi-pass AI Code Migration pipeline capable of porting entire multi-layer applications between stacks while preserving transactional safety. "
               "Let us begin with an overview of the system.")
    slide1.notes_slide.notes_text_frame.text = notes_1

    # ==================== SLIDE 2: PROJECT OVERVIEW (LIGHT THEME - 4 CARDS) ====================
    slide2 = prs.slides.add_slide(blank_layout)
    set_background(slide2, SLATE_50)
    add_slide_decorations(slide2, "Project Overview", NAVY, CYAN_500, 2)
    
    # 4 Cards layout (horizontal layout)
    card_width = Inches(2.7)
    card_height = Inches(4.5)
    top_pos = Inches(1.8)
    
    add_card(
        slide2, Inches(0.8), top_pos, card_width, card_height, WHITE, CYAN_500,
        "1. IDE Workspace", NAVY,
        [
            "**Workspace Ingestion**: Parses project structures in **~2.6 ms**.",
            "**Monaco Interface**: Tabbed syntax coloring and diff checks.",
            "**WebSocket PTY**: Streams terminal shell commands."
        ],
        SLATE_700
    )
    add_card(
        slide2, Inches(3.8), top_pos, card_width, card_height, WHITE, INDIGO_600,
        "2. AST Mapping", NAVY,
        [
            "**Full Scan AST**: Parses 100+ files in **~920 ms**.",
            "**Architecture Layout**: Automatic layer assignment (MVC/Three-Tier).",
            "**Symbol Search**: Class/API route semantic filters."
        ],
        SLATE_700
    )
    add_card(
        slide2, Inches(6.8), top_pos, card_width, card_height, WHITE, EMERALD_500,
        "3. Migration Agent", NAVY,
        [
            "**Multi-Language**: Converts between Java, Python, C#, JS/TS.",
            "**6 Migration Scopes**: From file segments to entire workspace.",
            "**Staged Workspace**: Keeps files isolated during conversion."
        ],
        SLATE_700
    )
    add_card(
        slide2, Inches(9.8), top_pos, card_width, card_height, WHITE, AMBER_500,
        "4. Transaction Safety", NAVY,
        [
            "**6-Pass Validation**: Syntax, imports, ORM check.",
            "**Manifest Backups**: Persists pre-merge snapshots.",
            "**Rollback Execution**: Reverts changes in **~1.2 ms**."
        ],
        SLATE_700
    )
    
    notes_2 = ("Our project provides a comprehensive dashboard containing two primary capabilities. "
               "First, the Brownfield IDE, which offers workspace parsing, Monaco-based file tree inspection, and terminal shell execution. "
               "Second, the AI Code Migration Agent, which allows porting code from one language and framework to another. "
               "The system ensures code safety by utilizing custom AST parsers and a 6-pass validation engine. "
               "Every file modification is done transactionally, backed by an instant rollback mechanism that runs in 1.2 milliseconds.")
    slide2.notes_slide.notes_text_frame.text = notes_2

    # ==================== SLIDE 3: PROBLEM STATEMENT (DARK THEME - RED/ORANGE ACCENT) ====================
    slide3 = prs.slides.add_slide(blank_layout)
    set_background(slide3, SLATE_900)
    add_slide_decorations(slide3, "The Legacy Code Challenge", WHITE, ROSE_500, 3)
    
    # 2 Big Cards
    card_width = Inches(5.6)
    card_height = Inches(4.5)
    top_pos = Inches(1.8)
    
    add_card(
        slide3, Inches(0.8), top_pos, card_width, card_height, SLATE_800, ROSE_500,
        "Codebase Complexity & Regression Risks", WHITE,
        [
            "**Technical Debt Accumulation**: Legacy applications run on unmapped layers, obsolete packages, and missing dependencies.",
            "**Friction & Context Loss**: Developers waste **up to 70% of their time** reading fragmented files trying to trace data flow paths.",
            "**Hidden Dependencies**: Modifying deep components without visual tools causes cascade bugs in distant, unexpected modules."
        ],
        WHITE
    )
    add_card(
        slide3, Inches(6.9), top_pos, card_width, card_height, SLATE_800, AMBER_500,
        "Migration Friction & Destructive Tooling", WHITE,
        [
            "**Manual Translation Costs**: Porting enterprise layers (C# -> Java, Python -> Java) is manual, slow, and error-prone.",
            "**Proprietary Model Lock-in**: Existing IDE automation tools force developers into single, specific AI cloud networks.",
            "**Destructive Disk Editing**: Standard AI agents write files directly to disk, risking codebase corruption if generation fails or is cut off."
        ],
        WHITE
    )
    
    notes_3 = ("Why does this system exist? In the enterprise world, legacy software systems represent a massive bottleneck. "
               "First, unmapped dependencies and context loss mean developers spend the majority of their day just reading code. "
               "Second, making changes is highly dangerous because of regression cascades. "
               "Third, code migrations are manually slow. "
               "Fourth, existing AI code assistants edit files directly on disk, which means if the network drops or the AI makes a syntax error, the codebase can easily be corrupted.")
    slide3.notes_slide.notes_text_frame.text = notes_3

    # ==================== SLIDE 4: PROJECT OBJECTIVES (LIGHT THEME - GREEN/TEAL ACCENT) ====================
    slide4 = prs.slides.add_slide(blank_layout)
    set_background(slide4, SLATE_50)
    add_slide_decorations(slide4, "Project Objectives & Design Mandates", NAVY, EMERALD_500, 4)
    
    # 4 grid cards (2x2 grid)
    card_w = Inches(5.6)
    card_h = Inches(2.1)
    
    add_card(
        slide4, Inches(0.8), Inches(1.8), card_w, card_h, WHITE, CYAN_500,
        "1. Instant Codebase Ingestion", NAVY,
        ["**AST Scanning**: Scan directories instantly to map symbols.", "**Layer Detection**: Identify controllers, services, database objects."],
        SLATE_700
    )
    add_card(
        slide4, Inches(6.9), Inches(1.8), card_w, card_h, WHITE, EMERALD_500,
        "2. Visual Impact Graphing", NAVY,
        ["**Interactive Map**: 3D graph showing file dependency links.", "**Risk Analysis**: Color-coded risk indicators prior to file updates."],
        SLATE_700
    )
    add_card(
        slide4, Inches(0.8), Inches(4.3), card_w, card_h, WHITE, INDIGO_600,
        "3. Staged isolated Generation", NAVY,
        ["**Staging Workspace**: Generated code written to isolation folder.", "**Syntax Sandboxing**: Clean compile validation before merge."],
        SLATE_700
    )
    add_card(
        slide4, Inches(6.9), Inches(4.3), card_w, card_h, WHITE, AMBER_500,
        "4. Transactional File Registry", NAVY,
        ["**Backup Snapshots**: Write pre-apply metadata and folders.", "**1-Click Revert**: Revert codebase with byte-for-byte guarantees."],
        SLATE_700
    )
    
    notes_4 = ("Our engineering goals are structured around 4 pillars. "
               "First, automatic AST ingestion to structure legacy code directories. "
               "Second, providing interactive 3D dependency graphs that show developers risk scores before editing. "
               "Third, enforcing staged isolated generation, meaning the code is generated inside a sandbox directory. "
               "Fourth, wrapping all write operations inside a transaction system, backing up files and logging changes for instant rollbacks.")
    slide4.notes_slide.notes_text_frame.text = notes_4

    # ==================== SLIDE 5: SYSTEM ARCHITECTURE (DARK THEME - THREE COLUMNS) ====================
    slide5 = prs.slides.add_slide(blank_layout)
    set_background(slide5, SLATE_900)
    add_slide_decorations(slide5, "Decoupled System Architecture", WHITE, CYAN_500, 5)
    
    # 3 vertical cards
    card_w = Inches(3.6)
    card_h = Inches(4.5)
    top_pos = Inches(1.8)
    
    add_card(
        slide5, Inches(0.8), top_pos, card_w, card_h, SLATE_800, CYAN_500,
        "Frontend Client Layer", WHITE,
        [
            "**Vanilla JS / HTML5 / CSS3**: High-performance, lightweight glassmorphism UI.",
            "**Monaco Editor API**: Integrated multi-tab editing and side-by-side diff panes.",
            "**Xterm.js Canvas**: Streams terminal prompt interactions via WebSockets."
        ],
        WHITE
    )
    add_card(
        slide5, Inches(4.8), top_pos, card_w, card_h, SLATE_800, INDIGO_600,
        "Backend API Server Layer", WHITE,
        [
            "**FastAPI / Uvicorn**: Asynchronous Python API gateway for zero-blocking.",
            "**Python AST Engine**: Computes dependencies, scans functions, class scopes.",
            "**PyWinPTY Wrapper**: Handles OS shell processes on Windows hosts."
        ],
        WHITE
    )
    add_card(
        slide5, Inches(8.8), top_pos, card_w, card_h, SLATE_800, EMERALD_500,
        "AI Provider Interface Layer", WHITE,
        [
            "**BaseLLMProvider Class**: Wraps model definitions, temperature settings.",
            "**Cloud / Local Adapters**: Connects Ollama, Gemini, Groq, and OpenRouter.",
            "**Failure Auto-Handler**: Offline rule fallback preserves basic stub generation."
        ],
        WHITE
    )
    
    notes_5 = ("The system architecture is decoupled into three tiers. "
               "First, the frontend contains the user interface, incorporating Microsoft's Monaco Editor for file editing and side-by-side diff displays, "
               "and Xterm.js for streaming shell logs. "
               "Second, the FastAPI backend parses directories using Python's native AST module and routes terminals via PyWinPTY. "
               "Third, the BaseLLMProvider class abstracts our AI endpoints, supporting local models like Ollama or cloud models like Gemini, Groq, and OpenAI.")
    slide5.notes_slide.notes_text_frame.text = notes_5

    # ==================== SLIDE 6: BROWNFIELD WORKFLOW (LIGHT THEME - TIMELINE LAYOUT) ====================
    slide6 = prs.slides.add_slide(blank_layout)
    set_background(slide6, SLATE_50)
    add_slide_decorations(slide6, "Brownfield IDE Workflow", NAVY, INDIGO_600, 6)
    
    # 5 horizontal layout blocks
    block_w = Inches(2.2)
    block_h = Inches(4.3)
    top_pos = Inches(2.0)
    
    add_card(
        slide6, Inches(0.8), top_pos, block_w, block_h, WHITE, CYAN_500,
        "1. Ingestion", NAVY,
        ["User opens path.", "Workspace scanner loads file tree.", "Identifies architectural folders."],
        SLATE_700
    )
    add_card(
        slide6, Inches(3.2), top_pos, block_w, block_h, WHITE, INDIGO_600,
        "2. Parse & Map", NAVY,
        ["AST scans code.", "Builds dynamic dependency lists.", "Renders interactive impact graph."],
        SLATE_700
    )
    add_card(
        slide6, Inches(5.6), top_pos, block_w, block_h, WHITE, EMERALD_500,
        "3. Prompt Agent", NAVY,
        ["Developer enters feature prompt.", "Agent classifies intent.", "Proposes change diff in-memory."],
        SLATE_700
    )
    add_card(
        slide6, Inches(8.0), top_pos, block_w, block_h, WHITE, AMBER_500,
        "4. Validate Checks", NAVY,
        ["Staged diff runs through 6 passes.", "Validates syntax, imports.", "Computes safety risk score."],
        SLATE_700
    )
    add_card(
        slide6, Inches(10.4), top_pos, block_w, block_h, WHITE, ROSE_500,
        "5. Apply / Undo", NAVY,
        ["Creates backup.", "Writes changes to active codebase.", "Rollback manifest log enabled."],
        SLATE_700
    )
    
    notes_6 = ("The IDE workflow is simple but secure. "
               "First, the developer opens a project folder. "
               "Second, the AST parser maps out structural dependencies and draws the graph. "
               "Third, the developer inputs a prompt, and the AI agent classifies the task and outlines a diff bundle. "
               "Fourth, the proposed bundle is sent to the validation engine, which runs compile and risk audits. "
               "Fifth, the code is committed transactionally, with a backup saved for immediate undo.")
    slide6.notes_slide.notes_text_frame.text = notes_6

    # ==================== SLIDE 7: AI PROVIDER LAYER (DARK THEME - VIOLET CARDS) ====================
    slide7 = prs.slides.add_slide(blank_layout)
    set_background(slide7, SLATE_900)
    add_slide_decorations(slide7, "AI Provider-Agnostic Layer", WHITE, INDIGO_600, 7)
    
    card_width = Inches(5.6)
    card_height = Inches(2.1)
    
    add_card(
        slide7, Inches(0.8), Inches(1.8), card_width, card_height, SLATE_800, CYAN_500,
        "Unified BaseLLMProvider Class", WHITE,
        [
            "**Interface Wrapper**: Standardizes prompt formatting, parameters (temp, tokens), and parsing.",
            "**Structured JSON Output**: Mandates JSON outputs for parsing errors, diff bundles, and risk scores."
        ],
        WHITE
    )
    add_card(
        slide7, Inches(6.9), Inches(1.8), card_width, card_height, SLATE_800, INDIGO_600,
        "Multi-Vendor Integration Support", WHITE,
        [
            "**Cloud Networks**: Native bindings for **Google Gemini, OpenAI GPT, Groq, and OpenRouter** APIs.",
            "**Local Servers**: Hooks directly to **Ollama** endpoints to ensure offline, on-premise privacy."
        ],
        WHITE
    )
    add_card(
        slide7, Inches(0.8), Inches(4.3), card_width, card_height, SLATE_800, AMBER_500,
        "Failover Logic & Offline Fallback", WHITE,
        [
            "**Offline Fallback**: Automatically invokes static rule parsers if connections or API keys fail.",
            "**Graceful Degrade**: Generates functional offline stubs to keep basic actions alive."
        ],
        WHITE
    )
    add_card(
        slide7, Inches(6.9), Inches(4.3), card_width, card_height, SLATE_800, EMERALD_500,
        "Runtime Hot-Swapping UI Panel", WHITE,
        [
            "**Environment Refresh**: Swaps access keys, host base URLs, and active models in the UI.",
            "**Zero Reload**: Updates AI targets dynamically with no server restarts required."
        ],
        WHITE
    )
    
    notes_7 = ("The AI provider layer is decoupled. The BaseLLMProvider handles formatting, parameters, and parses structured JSON outputs. "
               "It is compatible with Gemini, GPT-4, Groq, and local Ollama servers. "
               "If connections fail, the backend degrades gracefully by utilizing offline stub generators. "
               "API keys, endpoints, and models can be hot-swapped dynamically in the client dashboard.")
    slide7.notes_slide.notes_text_frame.text = notes_7

    # ==================== SLIDE 8: CODE MIGRATION WORKFLOW (LIGHT THEME - INFOGRAPHIC CARDS) ====================
    slide8 = prs.slides.add_slide(blank_layout)
    set_background(slide8, SLATE_50)
    add_slide_decorations(slide8, "AI Code Migration Agent Workflow", NAVY, EMERALD_500, 8)
    
    card_w = Inches(5.6)
    card_h = Inches(2.1)
    
    add_card(
        slide8, Inches(0.8), Inches(1.8), card_w, card_h, WHITE, CYAN_500,
        "1. Ingestion & Config", NAVY,
        ["Select target parameters (e.g. Python -> Java).", "Choose scope (File, Layer, Project) and strategy (Refactor)."],
        SLATE_700
    )
    add_card(
        slide8, Inches(6.9), Inches(1.8), card_w, card_h, WHITE, INDIGO_600,
        "2. Isolated Code Generation", NAVY,
        ["Extract source structures and load dependencies.", "Generate code inside staging directory (~/.brownfield-ide/migrations/)."],
        SLATE_700
    )
    add_card(
        slide8, Inches(0.8), Inches(4.3), card_w, card_h, WHITE, AMBER_500,
        "3. Multi-Pass Safety Validation", NAVY,
        ["Staged files are audited by the 6-pass checklist engine.", "Displays exact diffs, alerts warnings, and requests developer approvals."],
        SLATE_700
    )
    add_card(
        slide8, Inches(6.9), Inches(4.3), card_w, card_h, WHITE, EMERALD_500,
        "4. Transactional Apply & Revert", NAVY,
        ["Create file backups, merge changes, and save history logs.", "Supports byte-for-byte rollback in case of runtime defects."],
        SLATE_700
    )
    
    notes_8 = ("The Code Migration workflow handles large codebase translations safely. "
               "First, the developer selects the configuration and migration scope. "
               "Second, the generation engine writes all translated structures directly to a sandbox directory. "
               "Third, the developer audits files using the 6-pass validation engine. "
               "Fourth, the developer applies the files, writing backup snapshots to ensure safe rollbacks if needed.")
    slide8.notes_slide.notes_text_frame.text = notes_8

    # ==================== SLIDE 9: PHASE BREAKDOWN (DARK THEME - TIMELINE CARDS) ====================
    slide9 = prs.slides.add_slide(blank_layout)
    set_background(slide9, SLATE_900)
    add_slide_decorations(slide9, "Phase-Wise Implementation Breakdown", WHITE, AMBER_500, 9)
    
    card_w = Inches(5.6)
    card_h = Inches(2.1)
    
    add_card(
        slide9, Inches(0.8), Inches(1.8), card_w, card_h, SLATE_800, CYAN_500,
        "Phases 0 & 1: Backend Foundation", WHITE,
        [
            "**Workspace Init**: Schema layouts, file trees, configuration properties.",
            "**AST Core Parser**: Class scanners, methods lookup, architectural layers."
        ],
        WHITE
    )
    add_card(
        slide9, Inches(6.9), Inches(1.8), card_w, card_h, SLATE_800, INDIGO_600,
        "Phases 2 & 3: Workspace UI & Staging", WHITE,
        [
            "**Monaco Editor Tabs**: Visual diff view buffers, tab controls.",
            "**Websocket Shell Terminal**: Custom command execution pipeline."
        ],
        WHITE
    )
    add_card(
        slide9, Inches(0.8), Inches(4.3), card_w, card_h, SLATE_800, AMBER_500,
        "Phases 4 & 5: Validation & Dev Agent", WHITE,
        [
            "**6-Pass Validation Engine**: Automated checks on staged code.",
            "**AI Development Agent**: Chat console, diff matching, risk analysis."
        ],
        WHITE
    )
    add_card(
        slide9, Inches(6.9), Inches(4.3), card_w, card_h, SLATE_800, EMERALD_500,
        "Phases 6 & 7: History Registry & CLI", WHITE,
        [
            "**Backup & Undo Service**: Pre-write folder snapshots, history registries.",
            "**One-Click Start Batch**: Fast venv configure and API launch scripts."
        ],
        WHITE
    )
    
    notes_9 = ("The implementation was split into 8 phases. "
               "Phases 0 and 1 focused on directory management and AST parsing. "
               "Phases 2 and 3 implemented the tabbed Monaco interface, websocket PTY terminal, and isolated staging directories. "
               "Phases 4 and 5 introduced the 6-pass validation engine and AI Development Agent console. "
               "Finally, Phases 6 and 7 completed the transactional filesystem, undo services, and start.bat launch wrappers.")
    slide9.notes_slide.notes_text_frame.text = notes_9

    # ==================== SLIDE 10: TECHNOLOGY STACK (LIGHT THEME - 4 CARDS) ====================
    slide10 = prs.slides.add_slide(blank_layout)
    set_background(slide10, SLATE_50)
    add_slide_decorations(slide10, "Technology Stack & Core Tooling", NAVY, CYAN_500, 10)
    
    card_w = Inches(2.7)
    card_h = Inches(4.5)
    top_pos = Inches(1.8)
    
    add_card(
        slide10, Inches(0.8), top_pos, card_w, card_h, WHITE, CYAN_500,
        "Backend Server API", NAVY,
        [
            "**FastAPI & Uvicorn**: Asynchronous endpoints, routing controls, WebSocket connections.",
            "**Pydantic Schema**: Validates data inputs, configurations, payloads."
        ],
        SLATE_700
    )
    add_card(
        slide10, Inches(3.8), top_pos, card_w, card_h, WHITE, INDIGO_600,
        "AST Parsing Engine", NAVY,
        [
            "**Python AST Module**: Fast static scans of Python files without runtime compilers.",
            "**Custom Regex Map**: Resolves file layers in Java and JavaScript files."
        ],
        SLATE_700
    )
    add_card(
        slide10, Inches(6.8), top_pos, card_w, card_h, WHITE, EMERALD_500,
        "Frontend Client UI", NAVY,
        [
            "**Vanilla HTML5 / CSS3**: Glassmorphism CSS layout with custom theme styles.",
            "**Monaco Editor API**: Displays tab lists and side-by-side diff views."
        ],
        SLATE_700
    )
    add_card(
        slide10, Inches(9.8), top_pos, card_w, card_h, WHITE, AMBER_500,
        "OS Console Bindings", NAVY,
        [
            "**PyWinPTY Library**: Spawns OS shells on Windows Server endpoints.",
            "**Xterm.js Canvas**: Streams standard command prompts directly to browsers."
        ],
        SLATE_700
    )
    
    notes_10 = ("Our tech stack consists of lightweight and efficient libraries. "
                "FastAPI and Uvicorn handle backend APIs. "
                "Instead of heavy static scanners, we write custom AST algorithms using Python's AST library and regular expressions to parse codebases in milliseconds. "
                "The frontend UI utilizes Monaco Editor API for visual coding, while PyWinPTY and Xterm.js combine to stream interactive terminal consoles.")
    slide10.notes_slide.notes_text_frame.text = notes_10

    # ==================== SLIDE 11: UI WALKTHROUGH (LIGHT THEME - SPLIT SCREEN WITH SCREENSHOT) ====================
    slide11 = prs.slides.add_slide(blank_layout)
    set_background(slide11, SLATE_50)
    add_slide_decorations(slide11, "User Interface & Dashboard Walkthrough", NAVY, INDIGO_600, 11)
    
    # Left column text box
    left_box = slide11.shapes.add_textbox(Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.0))
    tf_l = left_box.text_frame
    tf_l.word_wrap = True
    
    bullets_s11 = [
        "**Workspace Explorer**: Sidebar showing the ingested directory hierarchy with lazy loading.",
        "**Monaco Editor Tabs**: Center pane showcasing code syntax and side-by-side AI diff matches.",
        "**Interactive Graph Canvas**: Top canvas rendering the **3D Architecture Impact Graph** showing file dependencies.",
        "**Console Terminal**: Bottom panel streaming WebSocket console execution prompts.",
        "**AI Code Migration**: Left control panel to set targets, scopes, and view migration progress."
    ]
    
    for idx, bp in enumerate(bullets_s11):
        p_bp = tf_l.add_paragraph() if idx > 0 else tf_l.paragraphs[0]
        p_bp.text = bp
        p_bp.font.name = "Calibri"
        p_bp.font.size = Pt(14)
        p_bp.space_after = Pt(8)
        p_bp.level = 0
        if "**" in bp:
            parts = bp.split("**")
            p_bp.text = ""
            for part_idx, part in enumerate(parts):
                run = p_bp.add_run()
                run.text = part
                run.font.name = "Calibri"
                run.font.size = Pt(14)
                if part_idx % 2 == 1:
                    run.font.bold = True
                    run.font.color.rgb = NAVY
                else:
                    run.font.color.rgb = SLATE_700
        else:
            p_bp.font.color.rgb = SLATE_700
            
    # Right column - Screenshot in Card Frame
    if os.path.exists(dest_img):
        # Card container for image
        img_card = slide11.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), Inches(1.8), Inches(5.7), Inches(4.2))
        img_card.fill.solid()
        img_card.fill.fore_color.rgb = WHITE
        img_card.line.color.rgb = INDIGO_600
        img_card.line.width = Pt(1.5)
        # Place image inside the card area
        slide11.shapes.add_picture(dest_img, Inches(6.9), Inches(1.9), width=Inches(5.5), height=Inches(4.0))
        
    notes_11 = ("The user interface offers a unified workspace dashboard. "
                "The left panel holds the file tree explorer. "
                "The center area runs Monaco Editor tabs, switching to a side-by-side diff when reviewing changes. "
                "The bottom houses the Xterm.js console for commands, while the top canvas visualizes file links. "
                "The right sidebar integrates our AI assistant chat and Code Migration controllers.")
    slide11.notes_slide.notes_text_frame.text = notes_11

    # ==================== SLIDE 12: VERIFICATION & BENCHMARKS (DARK THEME - GOLD & EMERALD CARDS) ====================
    slide12 = prs.slides.add_slide(blank_layout)
    set_background(slide12, SLATE_900)
    add_slide_decorations(slide12, "Verification Results & QA Benchmarks", WHITE, EMERALD_500, 12)
    
    card_w = Inches(5.6)
    card_h = Inches(2.1)
    
    add_card(
        slide12, Inches(0.8), Inches(1.8), card_w, card_h, SLATE_800, EMERALD_500,
        "100% Pass Integration Audits", WHITE,
        [
            "**64 / 64 Test Cases passed**: Verified filesystem reads, websocket console terminals, validation alerts, rollback systems.",
            "**Zero Known Application Bugs**: Codebase is fully stable, handles API offline states gracefully without crash logs."
        ],
        WHITE
    )
    add_card(
        slide12, Inches(6.9), Inches(1.8), card_w, card_h, SLATE_800, CYAN_500,
        "Fast Filesystem Latencies", WHITE,
        [
            "**Directory Ingestion**: **~2.6 ms** to load folders.",
            "**Interactive Graph**: Renders dependency nodes in **~15.2 ms**.",
            "**Transactional Rollback**: Reverts codebase files in **~1.2 ms**."
        ],
        WHITE
    )
    add_card(
        slide12, Inches(0.8), Inches(4.3), card_w, card_h, SLATE_800, AMBER_500,
        "Asynchronous Parse & Scan Speeds", WHITE,
        [
            "**100-File AST Scanning**: Scans classes and layers in **~920 ms**.",
            "**6-Pass Security Validation**: Audits syntax and imports in **~313 ms**."
        ],
        WHITE
    )
    add_card(
        slide12, Inches(6.9), Inches(4.3), card_w, card_h, SLATE_800, INDIGO_600,
        "System Robustness & Fault Tolerance", WHITE,
        [
            "**Retry & Fallback Handler**: Automatically retries API calls.",
            "**Local Executions**: Connects to on-premise models, protecting sensitive code."
        ],
        WHITE
    )
    
    notes_12 = ("The system has been verified through strict QA benchmarks. "
                "It successfully passed 100% of our 64 integration testing scenarios covering file parsing, WebSocket terminals, and rollbacks. "
                "Our performance is exceptionally fast. Directory trees load in 2.6 ms, "
                "100-file AST parsing runs in 920 ms, and transactional rollbacks complete in just 1.2 ms, ensuring zero developer lag.")
    slide12.notes_slide.notes_text_frame.text = notes_12

    # ==================== SLIDE 13: LIVE DEMO FLOW (LIGHT THEME - WALKTHROUGH CARDS) ====================
    slide13 = prs.slides.add_slide(blank_layout)
    set_background(slide13, SLATE_50)
    add_slide_decorations(slide13, "Live Demo Flow Scenario", NAVY, INDIGO_600, 13)
    
    # 5 step cards
    block_w = Inches(2.2)
    block_h = Inches(4.3)
    top_pos = Inches(2.0)
    
    add_card(
        slide13, Inches(0.8), top_pos, block_w, block_h, WHITE, CYAN_500,
        "Step 1: Load", NAVY,
        ["Select project folder.", "Directory loads in tree.", "AST scanner begins mapping."],
        SLATE_700
    )
    add_card(
        slide13, Inches(3.2), top_pos, block_w, block_h, WHITE, INDIGO_600,
        "Step 2: Inspect", NAVY,
        ["View dependency graph.", "Check class relations.", "Double-click nodes to edit."],
        SLATE_700
    )
    add_card(
        slide13, Inches(5.6), top_pos, block_w, block_h, WHITE, EMERALD_500,
        "Step 3: Modify", NAVY,
        ["Ask AI Agent to add a router check.", "Agent creates proposed diff.", "Displays side-by-side diff."],
        SLATE_700
    )
    add_card(
        slide13, Inches(8.0), top_pos, block_w, block_h, WHITE, AMBER_500,
        "Step 4: Verify", NAVY,
        ["Trigger validation.", "Checks syntax, layers, packages.", "Computes safety risk index."],
        SLATE_700
    )
    add_card(
        slide13, Inches(10.4), top_pos, block_w, block_h, WHITE, ROSE_500,
        "Step 5: Rollback", NAVY,
        ["Click Apply to write.", "Verify endpoint live in shell.", "Click Undo to revert files."],
        SLATE_700
    )
    
    notes_13 = ("In our live demo, we present a complete end-to-end scenario. "
                "First, we load a legacy python folder. "
                "Second, we inspect the dependency graph and double-click files to open tabs. "
                "Third, we prompt the AI agent to add an endpoint. "
                "Fourth, we run the 6-pass validation engine to check the diff. "
                "Fifth, we apply the change to write to disk, and then run a rollback to restore the original codebase instantly.")
    slide13.notes_slide.notes_text_frame.text = notes_13

    # ==================== SLIDE 14: FUTURE SCOPE (LIGHT THEME - INDIGO CARDS) ====================
    slide14 = prs.slides.add_slide(blank_layout)
    set_background(slide14, SLATE_50)
    add_slide_decorations(slide14, "Future Scope & Extensions", NAVY, INDIGO_600, 14)
    
    card_w = Inches(5.6)
    card_h = Inches(2.1)
    
    add_card(
        slide14, Inches(0.8), Inches(1.8), card_w, card_h, WHITE, CYAN_500,
        "Collaborative Rooms & Coding", NAVY,
        ["**Shared Code Sessions**: Multi-user shared workspaces, live editor sync.", "**WebSocket Terminals**: Multi-tenant shell terminal sharing."],
        SLATE_700
    )
    add_card(
        slide14, Inches(6.9), Inches(1.8), card_w, card_h, WHITE, INDIGO_600,
        "Deep AST Compiler Integrations", NAVY,
        ["**Native Compilers**: Connect Roslyn and Clang AST for deep static checks.", "**Type Declarations**: Full type resolve scanning for complex folders."],
        SLATE_700
    )
    add_card(
        slide14, Inches(0.8), Inches(4.3), card_w, card_h, WHITE, EMERALD_500,
        "Automated Test Generation Agent", NAVY,
        ["**Multi-Agent Tests**: Generates testing scripts (pytest, JUnit) automatically.", "**Edge-Case Scanning**: Checks code logic paths, builds test payloads."],
        SLATE_700
    )
    add_card(
        slide14, Inches(6.9), Inches(4.3), card_w, card_h, WHITE, AMBER_500,
        "Self-Hosted Code Models", NAVY,
        ["**Enterprise Fine-Tuning**: Hook self-hosted fine-tuned local models.", "**Context Customization**: Context windows optimized for legacy structures."],
        SLATE_700
    )
    
    notes_14 = ("Our future expansion plans cover four key upgrades. "
                "First, multi-user remote collaboration. "
                "Second, native compiler integrations (like Roslyn and Clang AST) for exact code resolution. "
                "Third, automated test suite generators. "
                "Fourth, support for self-hosted enterprise model fine-tunes to optimize output quality for specific legacy codebase patterns.")
    slide14.notes_slide.notes_text_frame.text = notes_14

    # ==================== SLIDE 15: CONCLUSION (DARK THEME - CYAN ACCENT) ====================
    slide15 = prs.slides.add_slide(blank_layout)
    set_background(slide15, SLATE_900)
    add_slide_decorations(slide15, "Conclusion & Summary", WHITE, CYAN_500, 15)
    
    # 2 Large vertical cards
    card_width = Inches(5.6)
    card_height = Inches(4.5)
    top_pos = Inches(1.8)
    
    add_card(
        slide15, Inches(0.8), top_pos, card_width, card_height, SLATE_800, CYAN_500,
        "Effective Modernization & True Code Safety", WHITE,
        [
            "**Non-Destructive Workflows**: Prevents code corruption by separating generation into isolated staging directories.",
            "**Transactional Integrity**: Manifest backups and byte-for-byte rollbacks protect codebases on apply.",
            "**Intuitive Visual Audits**: Dynamic graphs and 6-pass validation checklists help developers assess change risks easily."
        ],
        WHITE
    )
    add_card(
        slide15, Inches(6.9), top_pos, card_width, card_height, SLATE_800, INDIGO_600,
        "High Performance & Production Readiness", WHITE,
        [
            "**Lightweight & Fast**: Ingests folders in **~2.6 ms** and scans AST structures in **~920 ms**.",
            "**Provider Agnostic**: Unified APIs connect to local models (Ollama) or high-speed cloud networks (Gemini, Groq).",
            "**Stable Codebase**: Tested with **64/64 integration pass rate**, ready for faculty evaluation."
        ],
        WHITE
    )
    
    notes_15 = ("In conclusion, the Agentic Brownfield Development Environment and AI Code Migration Agent successfully addresses "
                "the friction and danger of legacy codebase modification and migration. By coupling dynamic visualization, "
                "isolated staging, 6-pass validation, and transactional rollback, the system provides a robust platform for developers. "
                "The project is fully validated, stable, and ready for our demonstration. Thank you, and I am now ready for your questions.")
    slide15.notes_slide.notes_text_frame.text = notes_15

    # Save presentation
    output_filename = "Brownfield_IDE_Migration_Agent_Presentation.pptx"
    try:
        prs.save(output_filename)
        print(f"Presentation saved successfully as '{output_filename}' in workspace root.")
    except PermissionError:
        alternative_filename = "Brownfield_IDE_Migration_Agent_Presentation_v2.pptx"
        print(f"[WARN] '{output_filename}' is locked or open in another application. Saving as '{alternative_filename}' instead.")
        prs.save(alternative_filename)
        print(f"Presentation saved successfully as '{alternative_filename}' in workspace root.")

if __name__ == "__main__":
    create_presentation()
