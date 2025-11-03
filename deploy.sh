#!/bin/bash
# Aliyun DNS Updater - Linux Deployment Script
# Supports both initial deployment and updates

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
LOG_DIR="/var/log/aliyun-dns"
LOG_FILE="$LOG_DIR/aliyun-dns-update.log"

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

# Check if running as root
check_root() {
    if [[ $EUID -eq 0 ]]; then
        print_warning "This script should not be run as root for security reasons."
        print_info "Some operations will use sudo when necessary."
        read -p "Continue anyway? (y/N) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
}

# Check Python installation
check_python() {
    print_header "Checking Python Installation"
    
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
        print_success "Python $PYTHON_VERSION found"
        
        # Check if version is 3.6 or higher
        if python3 -c "import sys; exit(0 if sys.version_info >= (3, 6) else 1)"; then
            print_success "Python version is compatible"
        else
            print_error "Python 3.6 or higher is required"
            exit 1
        fi
    else
        print_error "Python 3 is not installed"
        echo "Please install Python 3.6 or higher:"
        echo "  Ubuntu/Debian: sudo apt-get install python3 python3-pip python3-venv"
        echo "  CentOS/RHEL: sudo yum install python3 python3-pip"
        exit 1
    fi
}

# Setup virtual environment
setup_venv() {
    print_header "Setting up Virtual Environment"
    
    if [[ -d "$VENV_DIR" ]]; then
        print_info "Virtual environment already exists"
        read -p "Do you want to recreate it? (y/N) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            rm -rf "$VENV_DIR"
            python3 -m venv "$VENV_DIR"
            print_success "Virtual environment recreated"
        else
            print_info "Using existing virtual environment"
        fi
    else
        python3 -m venv "$VENV_DIR"
        print_success "Virtual environment created"
    fi
}

# Install dependencies
install_dependencies() {
    print_header "Installing Dependencies"
    
    # Activate virtual environment
    source "$VENV_DIR/bin/activate"
    
    # Upgrade pip
    pip install --upgrade pip > /dev/null 2>&1
    print_success "pip upgraded"
    
    # Install requirements
    if [[ -f "requirements.txt" ]]; then
        pip install -r requirements.txt
        print_success "Dependencies installed"
    else
        print_error "requirements.txt not found"
        exit 1
    fi
    
    deactivate
}

# Setup configuration
setup_config() {
    print_header "Setting up Configuration"
    
    # Check if user.env exists
    if [[ -f "user.env" ]]; then
        print_info "user.env already exists"
    else
        if [[ -f "env.example" ]]; then
            cp env.example user.env
            print_success "Created user.env from env.example"
            print_warning "Please edit user.env and add your Aliyun credentials!"
            
            read -p "Do you want to edit user.env now? (Y/n) " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Nn]$ ]]; then
                if command -v nano &> /dev/null; then
                    nano user.env
                elif command -v vim &> /dev/null; then
                    vim user.env
                elif command -v vi &> /dev/null; then
                    vi user.env
                else
                    print_warning "No text editor found. Please edit user.env manually."
                fi
            fi
        else
            print_error "env.example not found"
            exit 1
        fi
    fi
    
    # Validate configuration
    print_info "Validating configuration..."
    if source "$VENV_DIR/bin/activate" && python src/main.py --env-file user.env --dry-run > /dev/null 2>&1; then
        print_success "Configuration is valid"
        deactivate
    else
        print_error "Configuration validation failed"
        print_info "Please check your user.env file"
        deactivate
        exit 1
    fi
}

# Setup logging
setup_logging() {
    print_header "Setting up Logging"
    
    # Create log directory
    if [[ ! -d "$LOG_DIR" ]]; then
        sudo mkdir -p "$LOG_DIR"
        sudo chown "$USER:$USER" "$LOG_DIR"
        print_success "Log directory created: $LOG_DIR"
    else
        print_info "Log directory already exists: $LOG_DIR"
    fi
    
    # Create initial log file
    touch "$LOG_FILE"
    print_success "Log file ready: $LOG_FILE"
}

# Setup cron job
setup_cron() {
    print_header "Setting up Cron Job"
    
    # Create the cron command
    CRON_CMD="cd $SCRIPT_DIR && $SCRIPT_DIR/$VENV_DIR/bin/python $SCRIPT_DIR/src/main.py --env-file user.env >> $LOG_FILE 2>&1"
    
    # Check if cron job already exists
    if crontab -l 2>/dev/null | grep -q "$CRON_JOB_COMMENT"; then
        print_info "Cron job already exists"
        read -p "Do you want to update it? (y/N) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            # Remove old cron job
            crontab -l 2>/dev/null | grep -v "$CRON_JOB_COMMENT" | crontab -
            print_success "Old cron job removed"
        else
            print_info "Keeping existing cron job"
            return
        fi
    fi
    
    # Ask for cron schedule
    print_info "Select cron schedule:"
    echo "1) Every 5 minutes"
    echo "2) Every 10 minutes"
    echo "3) Every 30 minutes"
    echo "4) Every hour"
    echo "5) Every 6 hours"
    echo "6) Every day at 3:00 AM"
    echo "7) Custom"
    
    read -p "Choose option (1-7): " -n 1 -r
    echo
    
    case $REPLY in
        1) CRON_SCHEDULE="*/5 * * * *" ;;
        2) CRON_SCHEDULE="*/10 * * * *" ;;
        3) CRON_SCHEDULE="*/30 * * * *" ;;
        4) CRON_SCHEDULE="0 * * * *" ;;
        5) CRON_SCHEDULE="0 */6 * * *" ;;
        6) CRON_SCHEDULE="0 3 * * *" ;;
        7) 
            echo "Enter custom cron schedule (e.g., */10 * * * * for every 10 minutes):"
            read CRON_SCHEDULE
            ;;
        *)
            print_error "Invalid option"
            exit 1
            ;;
    esac
    
    # Add new cron job
    (crontab -l 2>/dev/null; echo "$CRON_JOB_COMMENT"; echo "$CRON_SCHEDULE $CRON_CMD") | crontab -
    print_success "Cron job added with schedule: $CRON_SCHEDULE"
}

# Create systemd service (alternative to cron)
create_systemd_service() {
    print_header "Creating Systemd Service (Optional)"
    
    read -p "Do you want to create a systemd service? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        return
    fi
    
    SERVICE_NAME="aliyun-dns-updater"
    SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
    TIMER_FILE="/etc/systemd/system/${SERVICE_NAME}.timer"
    
    # Create service file
    sudo tee "$SERVICE_FILE" > /dev/null << EOF
[Unit]
Description=Aliyun DNS Updater
After=network.target

[Service]
Type=oneshot
User=$USER
WorkingDirectory=$SCRIPT_DIR
ExecStart=$SCRIPT_DIR/$VENV_DIR/bin/python $SCRIPT_DIR/src/main.py --env-file user.env
StandardOutput=append:$LOG_FILE
StandardError=append:$LOG_FILE

[Install]
WantedBy=multi-user.target
EOF
    
    # Create timer file
    sudo tee "$TIMER_FILE" > /dev/null << EOF
[Unit]
Description=Run Aliyun DNS Updater every 10 minutes
Requires=${SERVICE_NAME}.service

[Timer]
OnBootSec=5min
OnUnitActiveSec=10min
Unit=${SERVICE_NAME}.service

[Install]
WantedBy=timers.target
EOF
    
    # Reload systemd and enable timer
    sudo systemctl daemon-reload
    sudo systemctl enable "${SERVICE_NAME}.timer"
    sudo systemctl start "${SERVICE_NAME}.timer"
    
    print_success "Systemd service and timer created"
    print_info "Service name: $SERVICE_NAME"
    print_info "Check status: sudo systemctl status ${SERVICE_NAME}.timer"
    print_info "View logs: sudo journalctl -u $SERVICE_NAME -f"
}

# Test the setup
test_setup() {
    print_header "Testing Setup"
    
    print_info "Running a test update (dry-run)..."
    source "$VENV_DIR/bin/activate"
    if python src/main.py --env-file user.env --dry-run; then
        print_success "Test passed! The updater is working correctly."
    else
        print_error "Test failed. Please check the configuration."
        deactivate
        exit 1
    fi
    deactivate
}

# Create utility scripts
create_utility_scripts() {
    print_header "Creating Utility Scripts"
    
    # Create run script
    cat > run.sh << 'EOF'
#!/bin/bash
# Run Aliyun DNS Updater manually

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

if [[ ! -d "venv" ]]; then
    echo "Error: Virtual environment not found. Please run deploy.sh first."
    exit 1
fi

source venv/bin/activate
python src/main.py --env-file user.env "$@"
deactivate
EOF
    chmod +x run.sh
    print_success "Created run.sh"
    
    # Create log viewer script
    cat > view-logs.sh << 'EOF'
#!/bin/bash
# View Aliyun DNS Updater logs

LOG_FILE="/var/log/aliyun-dns/aliyun-dns-update.log"

if [[ -f "$LOG_FILE" ]]; then
    tail -f "$LOG_FILE"
else
    echo "Log file not found: $LOG_FILE"
    exit 1
fi
EOF
    chmod +x view-logs.sh
    print_success "Created view-logs.sh"
    
    # Create update script
    cat > update.sh << 'EOF'
#!/bin/bash
# Update Aliyun DNS Updater

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "Updating Aliyun DNS Updater..."

# Pull latest changes if it's a git repository
if [[ -d ".git" ]]; then
    git pull origin main
fi

# Update dependencies
source venv/bin/activate
pip install --upgrade -r requirements.txt
deactivate

echo "Update complete!"
EOF
    chmod +x update.sh
    print_success "Created update.sh"
}

# Display summary
display_summary() {
    print_header "Deployment Complete!"
    
    echo -e "${GREEN}The Aliyun DNS Updater has been successfully deployed.${NC}"
    echo
    echo "Useful commands:"
    echo "  ./run.sh              - Run the updater manually"
    echo "  ./run.sh --dry-run    - Test without making changes"
    echo "  ./view-logs.sh        - View real-time logs"
    echo "  ./update.sh           - Update the application"
    echo "  crontab -l            - View cron jobs"
    echo
    echo "Log file location: $LOG_FILE"
    echo
    print_info "The DNS updater will run automatically according to your schedule."
}

# Main deployment flow
main() {
    print_header "Aliyun DNS Updater - Linux Deployment"
    
    check_root
    check_python
    setup_venv
    install_dependencies
    setup_config
    setup_logging
    setup_cron
    create_systemd_service
    test_setup
    create_utility_scripts
    display_summary
}

# Run main function
main
