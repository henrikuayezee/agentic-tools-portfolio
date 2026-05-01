# Fi Stats Generator - Java Version

A Java application that generates Financial Independence (FI) statistics and reports.

## Features

- Generate personalized FI statistics
- Calculate FI timeline and progress
- Detailed investment allocation breakdown
- Monthly financial breakdown
- Save reports to file
- Cross-platform executable

## Building

### Prerequisites
- Java 17 or higher
- Maven 3.6 or higher

### Build Commands

```bash
# Compile and package
mvn clean package

# Run the JAR
java -jar target/fi-stats-generator.jar

# Run the EXE (Windows)
target/fi-stats-generator.exe
```

### Build Outputs
- `target/fi-stats-generator.jar` - Executable JAR file
- `target/fi-stats-generator.exe` - Windows executable

## Usage

1. Run the application
2. Enter your name (optional)
3. Choose whether to generate a detailed report
4. Optionally save the report to a file

The application will generate various FI metrics including:
- Current net worth and income projections
- Savings rate calculations
- Investment allocation breakdown
- Timeline to financial independence
- Progress tracking

## Technical Details

- **Language**: Java 17
- **Build Tool**: Maven
- **Packaging**: Fat JAR with Launch4j for Windows EXE
- **Main Class**: `com.fistats.FiStatsGenerator`