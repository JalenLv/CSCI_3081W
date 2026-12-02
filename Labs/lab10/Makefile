# Makefile for Observer Pattern Lab - Stock Notification System

# Compiler and flags
CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -pthread -O2
INCLUDES = -Iinclude

# Directories
SRCDIR = src
INCDIR = include
OBJDIR = obj
BINDIR = bin

# Target executables
TARGET = $(BINDIR)/stock_monitor
TEST_TARGET = $(BINDIR)/test

# Source files
SOURCES = $(wildcard $(SRCDIR)/*.cpp)
OBJECTS = $(SOURCES:$(SRCDIR)/%.cpp=$(OBJDIR)/%.o)

# Filter out main.cpp for library objects (used by test)
LIB_SOURCES = $(filter-out $(SRCDIR)/main.cpp, $(SOURCES))
LIB_OBJECTS = $(LIB_SOURCES:$(SRCDIR)/%.cpp=$(OBJDIR)/%.o)

# Header files for dependency tracking
HEADERS = $(wildcard $(INCDIR)/*.h)

# Default target
all: directories $(TARGET)

# Create necessary directories
directories:
	@mkdir -p $(OBJDIR) $(BINDIR)

# Link the main executable
$(TARGET): $(OBJECTS)
	@echo "Linking $@..."
	@$(CXX) $(OBJECTS) -o $@ $(CXXFLAGS)
	@echo "Build complete! Run with: ./$(TARGET)"

# Link the test executable
$(TEST_TARGET): $(LIB_OBJECTS) $(OBJDIR)/test.o
	@echo "Linking test executable..."
	@$(CXX) $(LIB_OBJECTS) $(OBJDIR)/test.o -o $@ $(CXXFLAGS)
	@echo "Test build complete!"

# Compile source files
$(OBJDIR)/%.o: $(SRCDIR)/%.cpp $(HEADERS)
	@echo "Compiling $<..."
	@$(CXX) $(CXXFLAGS) $(INCLUDES) -c $< -o $@

# Compile test file
$(OBJDIR)/test.o: test.cpp $(HEADERS)
	@echo "Compiling test.cpp..."
	@$(CXX) $(CXXFLAGS) $(INCLUDES) -c $< -o $@

# Clean build files
clean:
	@echo "Cleaning build files..."
	@rm -rf $(OBJDIR) $(BINDIR)
	@echo "Clean complete!"

# Force rebuild
rebuild: clean all

# Run the main program
run: $(TARGET)
	@echo "Running Stock Monitor..."
	@./$(TARGET)

# Build and run tests
test: $(TEST_TARGET)
	@echo "Running tests..."
	@./$(TEST_TARGET)

# Debug build
debug: CXXFLAGS += -g -DDEBUG
debug: all

# Help target
help:
	@echo "Available targets:"
	@echo "  all      - Build the project (default)"
	@echo "  test     - Build and run tests"
	@echo "  clean    - Remove build files"
	@echo "  rebuild  - Clean and build"
	@echo "  run      - Build and run the program"
	@echo "  debug    - Build with debug symbols"
	@echo "  help     - Show this help message"

# Phony targets
.PHONY: all clean rebuild run test debug help directories

# Dependencies
$(OBJDIR)/main.o: $(SRCDIR)/main.cpp $(INCDIR)/Stock.h $(INCDIR)/User.h $(INCDIR)/NotificationPanel.h
$(OBJDIR)/Stock.o: $(SRCDIR)/Stock.cpp $(INCDIR)/Stock.h $(INCDIR)/Subject.h $(INCDIR)/Observer.h
$(OBJDIR)/User.o: $(SRCDIR)/User.cpp $(INCDIR)/User.h $(INCDIR)/Observer.h
$(OBJDIR)/NotificationPanel.o: $(SRCDIR)/NotificationPanel.cpp $(INCDIR)/NotificationPanel.h $(INCDIR)/Observer.h
$(OBJDIR)/Subject.o: $(SRCDIR)/Subject.cpp $(INCDIR)/Subject.h $(INCDIR)/Observer.h
$(OBJDIR)/test.o: test.cpp $(INCDIR)/Stock.h $(INCDIR)/User.h $(INCDIR)/NotificationPanel.h