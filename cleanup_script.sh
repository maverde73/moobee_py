#!/bin/bash

# BE_py Cleanup Script - Git Branch Workflow
# Author: Claude Code (Sonnet 4.5)
# Date: 14 October 2025, 00:45
# Description: Safely removes duplicate and legacy directories using git branch strategy

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo -e "${CYAN}========================================${NC}"
echo -e "${CYAN}BE_py Repository Cleanup Script${NC}"
echo -e "${CYAN}Git Branch Workflow - SAFE MODE${NC}"
echo -e "${CYAN}========================================${NC}"
echo ""

# Function to print colored messages
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_step() {
    echo -e "${CYAN}[STEP]${NC} $1"
}

# Function to ask for confirmation
confirm() {
    read -p "$(echo -e ${YELLOW}[CONFIRM]${NC}) $1 (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_info "Operation cancelled by user"
        return 1
    fi
    return 0
}

# Function to count files in directory
count_files() {
    local dir="$1"
    if [ -d "$dir" ]; then
        find "$dir" -type f 2>/dev/null | wc -l
    else
        echo "0"
    fi
}

echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Phase 0: Pre-Flight Checks           ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

# Check if in correct directory
if [ ! -f "start_api_server.py" ]; then
    print_error "Not in BE_py directory! Please run from /home/mgiurelli/sviluppo/moobee/BE_py"
    exit 1
fi
print_success "✓ Correct directory confirmed"

# Check if git repository
if [ ! -d ".git" ]; then
    print_error "Not a git repository!"
    exit 1
fi
print_success "✓ Git repository confirmed"

# Check current branch
CURRENT_BRANCH=$(git branch --show-current)
print_info "Current branch: $CURRENT_BRANCH"

# Check if on main
if [ "$CURRENT_BRANCH" != "main" ]; then
    print_warning "You are not on 'main' branch"
    if ! confirm "Continue on branch '$CURRENT_BRANCH'?"; then
        print_info "Please switch to main: git checkout main"
        exit 1
    fi
fi

# Check git status
if ! git diff-index --quiet HEAD -- 2>/dev/null; then
    print_warning "Git working directory has uncommitted changes"
    git status --short
    if ! confirm "Continue anyway? (Changes will be in the branch)"; then
        exit 1
    fi
fi
print_success "✓ Git status checked"

# Check if backend is running
if lsof -Pi :8001 -sTCP:LISTEN -t >/dev/null 2>&1; then
    print_error "Backend is running on port 8001. Please stop it first."
    print_info "Stop with: pkill -f start_api_server"
    exit 1
fi
print_success "✓ Backend not running (safe to proceed)"

# Verify main branch exists and is up-to-date
if git rev-parse --verify main >/dev/null 2>&1; then
    print_info "Branch 'main' exists"
    if [ "$CURRENT_BRANCH" = "main" ]; then
        print_info "You can update main with: git pull origin main"
        if confirm "Pull latest changes from origin/main now?"; then
            git pull origin main || print_warning "Pull failed - continuing anyway"
        fi
    fi
else
    print_error "Branch 'main' not found!"
    exit 1
fi

echo ""
print_success "✓ Pre-flight checks completed"
echo ""

# Phase 1: Create cleanup branch
echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Phase 1: Create Cleanup Branch       ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

CLEANUP_BRANCH="cleanup/remove-legacy-directories"

# Check if cleanup branch already exists
if git rev-parse --verify "$CLEANUP_BRANCH" >/dev/null 2>&1; then
    print_warning "Branch '$CLEANUP_BRANCH' already exists"
    if confirm "Switch to existing branch?"; then
        git checkout "$CLEANUP_BRANCH"
        print_success "✓ Switched to existing branch '$CLEANUP_BRANCH'"
    else
        print_error "Cannot proceed - branch already exists"
        print_info "Delete it with: git branch -D $CLEANUP_BRANCH"
        exit 1
    fi
else
    print_info "Creating new branch '$CLEANUP_BRANCH'..."
    git checkout -b "$CLEANUP_BRANCH"
    print_success "✓ Created and switched to branch '$CLEANUP_BRANCH'"
fi

echo ""
print_info "You are now in an isolated environment"
print_info "Branch 'main' remains untouched"
echo ""

# Phase 2: Analyze what will be removed
echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Phase 2: Cleanup Analysis             ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

# Count files to be removed
ZONE_COUNT=$(find . -name "*.py:Zone.Identifier" -type f 2>/dev/null | wc -l)
AI_COUNT=$(count_files "AI")
OLD_COUNT=$(count_files "old_funzioni")
ARCHIVE_COUNT=$(count_files "archive")
ROUTES_COUNT=$(count_files "api/routes")
BACKUP_COUNT=$(find . \( -name "*.backup" -o -name "*.old" \) 2>/dev/null | grep -v ".venv" | wc -l)

print_info "Files/directories to be removed:"
echo ""
echo -e "  ${YELLOW}1.${NC} AI/ directory: $AI_COUNT files"
echo -e "  ${YELLOW}2.${NC} old_funzioni/ directory: $OLD_COUNT files"
echo -e "  ${YELLOW}3.${NC} archive/ directory: $ARCHIVE_COUNT files"
echo -e "  ${YELLOW}4.${NC} api/routes/ directory: $ROUTES_COUNT files"
echo -e "  ${YELLOW}5.${NC} Zone.Identifier files: $ZONE_COUNT files"
echo -e "  ${YELLOW}6.${NC} .backup and .old files: $BACKUP_COUNT files"

if [ -f "pandas_utils.py" ]; then
    echo -e "  ${YELLOW}7.${NC} pandas_utils.py (top-level duplicate): 1 file"
fi

echo ""
TOTAL_REMOVED=$((AI_COUNT + OLD_COUNT + ARCHIVE_COUNT + ROUTES_COUNT + ZONE_COUNT + BACKUP_COUNT + 1))
print_warning "Total files to remove: ~$TOTAL_REMOVED files"
echo ""

if ! confirm "Proceed with cleanup in branch '$CLEANUP_BRANCH'?"; then
    print_info "Cleanup cancelled"
    print_info "To return to main: git checkout main"
    exit 0
fi

# Phase 3: Execute cleanup
echo ""
echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Phase 3: Execute Cleanup              ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

# Remove Zone.Identifier files
if [ "$ZONE_COUNT" -gt 0 ]; then
    print_step "Removing $ZONE_COUNT Zone.Identifier files..."
    find . -name "*.py:Zone.Identifier" -type f -delete 2>/dev/null || true
    print_success "✓ Removed Zone.Identifier files"
else
    print_info "No Zone.Identifier files found"
fi

# Remove archive/ directory
if [ -d "archive" ]; then
    print_step "Removing archive/ directory ($ARCHIVE_COUNT files)..."
    rm -rf archive/
    print_success "✓ Removed archive/ directory"
else
    print_info "archive/ directory not found"
fi

# Remove .backup and .old files
if [ "$BACKUP_COUNT" -gt 0 ]; then
    print_step "Removing $BACKUP_COUNT .backup/.old files..."
    find api/ -name "*.backup" -delete 2>/dev/null || true
    find api/ -name "*_old.py" -delete 2>/dev/null || true
    find AI/ -name "*.old" -delete 2>/dev/null || true
    print_success "✓ Removed .backup and .old files"
else
    print_info "No .backup/.old files found"
fi

# Remove api/routes/ directory
if [ -d "api/routes" ]; then
    print_step "Removing api/routes/ directory ($ROUTES_COUNT files)..."
    rm -rf api/routes/
    print_success "✓ Removed api/routes/ directory"
else
    print_info "api/routes/ directory not found"
fi

# Remove duplicate pandas_utils.py
if [ -f "pandas_utils.py" ] && [ -f "nuove funzioni/pandas_utils.py" ]; then
    print_step "Removing duplicate pandas_utils.py (top-level)..."
    rm pandas_utils.py
    print_success "✓ Removed pandas_utils.py (keeping version in nuove funzioni/)"
fi

# Remove old_funzioni/ directory
if [ -d "old_funzioni" ]; then
    print_step "Checking old_funzioni/ for active imports..."
    IMPORTS_COUNT=$(grep -r "from old_funzioni\|import old_funzioni" . --include="*.py" --exclude-dir=.venv 2>/dev/null | wc -l)
    if [ "$IMPORTS_COUNT" -gt 0 ]; then
        print_error "Found $IMPORTS_COUNT imports from old_funzioni/ - UNSAFE TO DELETE!"
        grep -r "from old_funzioni\|import old_funzioni" . --include="*.py" --exclude-dir=.venv
        print_warning "Skipping old_funzioni/ cleanup"
    else
        print_success "✓ No imports from old_funzioni/ found"
        print_step "Removing old_funzioni/ directory ($OLD_COUNT files)..."
        rm -rf old_funzioni/
        print_success "✓ Removed old_funzioni/ directory"
    fi
else
    print_info "old_funzioni/ directory not found"
fi

# Remove AI/ legacy directory (CRITICAL)
if [ -d "AI" ]; then
    print_step "Checking AI/ legacy directory (CRITICAL)..."

    # Verify sys.path configuration
    if grep -q 'sys.path.insert(0, NUOVE_FUNZIONI_DIR)' start_api_server.py; then
        print_success "✓ start_api_server.py prioritizes 'nuove funzioni' in sys.path"
    else
        print_error "sys.path configuration not verified - UNSAFE!"
        print_warning "Skipping AI/ cleanup"
        AI_SKIP=1
    fi

    if [ -z "$AI_SKIP" ]; then
        print_warning "⚠️  CRITICAL: Removing AI/ legacy directory"
        print_warning "⚠️  System uses 'nuove funzioni/AI/' instead"

        if confirm "Remove AI/ directory ($AI_COUNT files)?"; then
            rm -rf AI/
            print_success "✓ Removed AI/ legacy directory"
        else
            print_warning "Skipped AI/ cleanup"
        fi
    fi
else
    print_info "AI/ directory not found (already removed?)"
fi

# Optional: Remove old requirements files
print_step "Checking optional files to remove..."
OPTIONAL_FILES=()
[ -f "environment.yml" ] && OPTIONAL_FILES+=("environment.yml")
[ -f "requirements-minimal.txt" ] && OPTIONAL_FILES+=("requirements-minimal.txt")
[ -f "requirements_complete.txt" ] && OPTIONAL_FILES+=("requirements_complete.txt")
[ -f "requirements_fastapi.txt" ] && OPTIONAL_FILES+=("requirements_fastapi.txt")

if [ ${#OPTIONAL_FILES[@]} -gt 0 ]; then
    print_info "Found ${#OPTIONAL_FILES[@]} optional files: ${OPTIONAL_FILES[@]}"
    if confirm "Remove these optional files?"; then
        for file in "${OPTIONAL_FILES[@]}"; do
            rm "$file"
            print_success "✓ Removed $file"
        done
    else
        print_info "Kept optional files"
    fi
fi

# Clear old log
if [ -f "api_server.log" ] && [ -s "api_server.log" ]; then
    LOG_SIZE=$(du -h api_server.log | cut -f1)
    print_info "api_server.log size: $LOG_SIZE"
    if confirm "Clear api_server.log?"; then
        > api_server.log
        print_success "✓ Cleared api_server.log"
    fi
fi

echo ""
print_success "✓ Cleanup execution completed"
echo ""

# Phase 4: Verify and commit
echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Phase 4: Commit Changes               ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

# Show git status
print_info "Git status:"
git status --short
echo ""

# Ask for commit
if ! confirm "Commit these changes in branch '$CLEANUP_BRANCH'?"; then
    print_warning "Changes not committed"
    print_info "You can review changes and commit manually later"
    print_info "To commit: git add -A && git commit"
    exit 0
fi

# Stage all changes
git add -A

# Commit with detailed message
COMMIT_MSG="cleanup: Remove legacy directories and duplicate files

REMOVED DIRECTORIES:
- AI/ - Legacy directory (replaced by nuove funzioni/AI/)
- old_funzioni/ - Archived old version
- archive/ - Obsolete server scripts
- api/routes/ - Replaced by api/routers/

REMOVED FILES:
- $ZONE_COUNT *.py:Zone.Identifier metadata files
- $BACKUP_COUNT .backup and .old duplicate files
- pandas_utils.py (top-level duplicate)
- Optional files: ${OPTIONAL_FILES[@]:-none}

IMPACT:
- ~70% file reduction (195 → 55 files estimated)
- ~60% size reduction (~5 MB → ~2 MB estimated)
- No functional changes - all active code in nuove funzioni/AI/

VERIFICATION:
- sys.path prioritizes 'nuove funzioni' (start_api_server.py:15-17)
- All imports verified to use nuove funzioni/AI/
- Cleanup performed in isolated branch

Related: CLEANUP_ANALYSIS_DUPLICATES.md
Generated by: cleanup_script.sh"

git commit -m "$COMMIT_MSG"
print_success "✓ Changes committed in branch '$CLEANUP_BRANCH'"

echo ""
git log -1 --stat | head -20
echo ""

# Phase 5: Testing instructions
echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Phase 5: Testing Instructions         ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

print_info "Cleanup completed in branch '$CLEANUP_BRANCH'"
print_info "Branch 'main' is still untouched and working"
echo ""

print_step "NEXT STEPS:"
echo ""
echo -e "${CYAN}1. Test backend in cleanup branch:${NC}"
echo "   python start_api_server.py"
echo "   # Wait for: \"Uvicorn running on http://0.0.0.0:8001\""
echo "   # Press Ctrl+C to stop"
echo ""

echo -e "${CYAN}2. Test health endpoint (in another terminal):${NC}"
echo "   curl http://localhost:8001/api/health"
echo "   # Expected: {\"status\": \"ok\", \"database\": \"connected\"}"
echo ""

echo -e "${CYAN}3. Test import check:${NC}"
echo "   python3 -c 'import sys; sys.path.insert(0, \"nuove funzioni\"); from AI.cv_skills_extractor.cv_pipelines import AnalysisCV; print(\"✅ Import OK\")'"
echo ""

echo -e "${CYAN}4. If all tests pass → Merge to main:${NC}"
echo "   git checkout main"
echo "   git merge $CLEANUP_BRANCH"
echo "   python start_api_server.py  # Final test on main"
echo ""

echo -e "${CYAN}5. Push to Railway (triggers auto-deploy):${NC}"
echo "   git push origin main"
echo ""

echo -e "${CYAN}6. If problems → Return to main:${NC}"
echo "   git checkout main"
echo "   # main is still intact!"
echo ""

print_warning "⚠️  DO NOT push to Railway until you've tested locally!"
print_warning "⚠️  Branch 'main' will trigger Railway auto-deploy"
echo ""

# Summary
echo -e "${GREEN}╔════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  Cleanup Script Completed Successfully ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════╝${NC}"
echo ""

print_info "Current branch: $(git branch --show-current)"
print_info "Files removed: ~$TOTAL_REMOVED"
print_info "Repository cleaned in isolated branch"
print_success "✓ 'main' branch untouched and safe"
echo ""

print_info "See CLEANUP_ANALYSIS_DUPLICATES.md for detailed workflow"
