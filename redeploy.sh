#!/bin/bash
# Aliyun DNS Updater - Redeploy/Update Script
# For updating an existing deployment

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Configuration
VENV_DIR="venv"
CRON_JOB_COMMENT="# Aliyun DNS Updater"
SERVICE_NAME="aliyun-dns-updater"

# Functions
print_header() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

# Check deployment status
check_deployment() {
    print_header "Checking Current Deployment"
    
    if [[ ! -d "$VENV_DIR" ]]; then
        print_error "Virtual environment not found"
        print_info "Please run deploy.sh for initial deployment"
        exit 1
    fi
    
    if [[ ! -f "user.env" ]]; then
        print_error "Configuration file (user.env) not found"
        print_info "Please run deploy.sh for initial deployment"
        exit 1
    fi
    
    print_success "Existing deployment found"
}

# Backup configuration
backup_config() {
    print_header "Backing up Configuration"
    
    BACKUP_DIR="backups/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$BACKUP_DIR"
    
    # Backup user.env
    if [[ -f "user.env" ]]; then
        cp user.env "$BACKUP_DIR/"
        print_success "Backed up user.env to $BACKUP_DIR"
    fi
    
    # Backup any custom configurations
    if [[ -f ".env" ]]; then
        cp .env "$BACKUP_DIR/" 2>/dev/null || true
    fi
}

# Stop services
stop_services() {
    print_header "Stopping Services"
    
    # Check if systemd service exists
    if systemctl list-unit-files | grep -q "${SERVICE_NAME}.timer"; then
        print_info "Stopping systemd timer..."
        sudo systemctl stop "${SERVICE_NAME}.timer" 2>/dev/null || true
        print_success "Systemd timer stopped"
    fi
    
    # Note: Cron jobs will continue running
    print_info "Note: Cron jobs will be updated after deployment"
}

# Update code
update_code() {
    print_header "Updating Code"
    
    # If it's a git repository
    if [[ -d ".git" ]]; then
        print_info "Git repository detected"
        
        # Check for uncommitted changes
        if ! git diff --quiet || ! git diff --cached --quiet; then
            print_warning "Uncommitted changes detected"
            git status --short
            read -p "Continue anyway? (y/N) " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                exit 1
            fi
        fi
        
        # Pull latest changes
        print_info "Pulling latest changes..."
        git pull origin main || git pull origin master || {
            print_error "Failed to pull from remote repository"
            print_info "Please resolve any conflicts manually"
            exit 1
        }
        print_success "Code updated from repository"
    else
        print_info "Not a git repository, skipping code update"
        print_info "Please update code manually if needed"
    fi
}

# Update dependencies
update_dependencies() {
    print_header "Updating Dependencies"
    
    source "$VENV_DIR/bin/activate"
    
    # Upgrade pip first
    print_info "Upgrading pip..."
    pip install --upgrade pip > /dev/null 2>&1
    print_success "pip upgraded"
    
    # Update all packages
    print_info "Updating Python packages..."
    pip install --upgrade -r requirements.txt
    print_success "Dependencies updated"
    
    deactivate
}

# Migrate configuration
migrate_config() {
    print_header "Checking Configuration"
    
    # Compare env.example with user.env to check for new variables
    if [[ -f "env.example" ]] && [[ -f "user.env" ]]; then
        print_info "Checking for new configuration options..."
        
        # Extract variable names from both files
        NEW_VARS=$(grep -E '^[A-Z_]+=' env.example | cut -d'=' -f1 | sort)
        EXISTING_VARS=$(grep -E '^[A-Z_]+=' user.env | cut -d'=' -f1 | sort)
        
        # Find missing variables
        MISSING_VARS=$(comm -23 <(echo "$NEW_VARS") <(echo "$EXISTING_VARS"))
        
        if [[ -n "$MISSING_VARS" ]]; then
            print_warning "New configuration variables found:"
            echo "$MISSING_VARS"
            print_info "Please review env.example and update user.env if needed"
        else
            print_success "Configuration is up to date"
        fi
    fi
}

# Update cron job
update_cron() {
    print_header "Updating Cron Job"
    
    # Check if cron job exists
    if crontab -l 2>/dev/null | grep -q "$CRON_JOB_COMMENT"; then
        print_info "Existing cron job found"
        
        # Extract current schedule
        CURRENT_CRON=$(crontab -l 2>/dev/null | grep -A1 "$CRON_JOB_COMMENT" | tail -1)
        CURRENT_SCHEDULE=$(echo "$CURRENT_CRON" | awk '{print $1" "$2" "$3" "$4" "$5}')
        
        print_info "Current schedule: $CURRENT_SCHEDULE"
        read -p "Keep this schedule? (Y/n) " -n 1 -r
        echo
        
        if [[ $REPLY =~ ^[Nn]$ ]]; then
            # Remove old cron job
            crontab -l 2>/dev/null | grep -v "$CRON_JOB_COMMENT" | grep -v "aliyun-domain" | crontab -
            
            # Re-run cron setup from deploy.sh
            source deploy.sh
            setup_cron
        else
            print_success "Keeping existing cron schedule"
        fi
    else
        print_info "No cron job found, skipping"
    fi
}

# Update systemd service
update_systemd() {
    print_header "Updating Systemd Service"
    
    if systemctl list-unit-files | grep -q "${SERVICE_NAME}.service"; then
        print_info "Systemd service found"
        
        # Reload service definition
        sudo systemctl daemon-reload
        
        # Restart timer if it was running
        if systemctl is-enabled "${SERVICE_NAME}.timer" &>/dev/null; then
            sudo systemctl restart "${SERVICE_NAME}.timer"
            print_success "Systemd timer restarted"
        fi
    else
        print_info "No systemd service found, skipping"
    fi
}

# Test updated deployment
test_deployment() {
    print_header "Testing Updated Deployment"
    
    print_info "Running test (dry-run)..."
    source "$VENV_DIR/bin/activate"
    
    if python src/main.py --env-file user.env --dry-run; then
        print_success "Test passed! The updated deployment is working."
    else
        print_error "Test failed!"
        print_info "Rolling back might be needed. Check backups directory."
        deactivate
        exit 1
    fi
    
    deactivate
}

# Clean up old files
cleanup() {
    print_header "Cleaning Up"
    
    # Remove old Python cache
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find . -type f -name "*.pyc" -delete 2>/dev/null || true
    print_success "Cleaned Python cache"
    
    # Clean old backups (keep last 10)
    if [[ -d "backups" ]]; then
        BACKUP_COUNT=$(ls -1 backups | wc -l)
        if [[ $BACKUP_COUNT -gt 10 ]]; then
            ls -1t backups | tail -n +11 | xargs -I {} rm -rf "backups/{}"
            print_success "Cleaned old backups"
        fi
    fi
}

# Display update summary
display_summary() {
    print_header "Update Complete!"
    
    echo -e "${GREEN}The Aliyun DNS Updater has been successfully updated.${NC}"
    echo
    echo "What was updated:"
    echo "  • Code (if using git)"
    echo "  • Python dependencies"
    echo "  • Configuration checked"
    echo "  • Services restarted"
    echo
    echo "Your configuration backup is saved in: $BACKUP_DIR"
    echo
    print_info "The DNS updater is now running with the updated version."
}

# Main update flow
main() {
    print_header "Aliyun DNS Updater - Update Deployment"
    
    check_deployment
    backup_config
    stop_services
    update_code
    update_dependencies
    migrate_config
    update_cron
    update_systemd
    test_deployment
    cleanup
    display_summary
}

# Run main function
main
