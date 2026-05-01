package com.fistats;

import java.io.*;
import java.util.*;
import java.util.concurrent.ThreadLocalRandom;

public class FiStatsGenerator {
    
    private static final String[] METRICS = {
        "Portfolio Value", "Monthly Income", "Expenses", "Savings Rate", 
        "Investment Returns", "Debt-to-Income Ratio", "Emergency Fund Months",
        "Net Worth", "Annual Income", "Investment Allocation"
    };
    
    private static final String[] CATEGORIES = {
        "Stocks", "Bonds", "Real Estate", "Cash", "Crypto", "Commodities"
    };

    public static void main(String[] args) {
        System.out.println("=== Fi Stats Generator ===");
        System.out.println("Generating Financial Independence Statistics...\n");
        
        Scanner scanner = new Scanner(System.in);
        
        try {
            System.out.print("Enter your name (or press Enter for 'User'): ");
            String name = scanner.nextLine().trim();
            if (name.isEmpty()) {
                name = "User";
            }
            
            System.out.print("Generate detailed report? (y/n): ");
            boolean detailed = scanner.nextLine().trim().toLowerCase().startsWith("y");
            
            generateStats(name, detailed);
            
            System.out.print("\nSave report to file? (y/n): ");
            if (scanner.nextLine().trim().toLowerCase().startsWith("y")) {
                saveToFile(name, detailed);
            }
            
        } catch (Exception e) {
            System.err.println("Error: " + e.getMessage());
        } finally {
            scanner.close();
        }
        
        System.out.println("\nPress Enter to exit...");
        try {
            System.in.read();
        } catch (IOException e) {
            // Ignore
        }
    }
    
    private static void generateStats(String name, boolean detailed) {
        System.out.println("Financial Stats for: " + name);
        System.out.println("Generated on: " + new Date());
        System.out.println("=" + "=".repeat(40));
        
        // Basic FI metrics
        double currentAge = 25 + ThreadLocalRandom.current().nextDouble() * 15;
        double fiAge = currentAge + 10 + ThreadLocalRandom.current().nextDouble() * 15;
        double netWorth = ThreadLocalRandom.current().nextDouble(50000, 2000000);
        double annualIncome = ThreadLocalRandom.current().nextDouble(50000, 200000);
        double savingsRate = ThreadLocalRandom.current().nextDouble(0.15, 0.65);
        
        System.out.printf("Current Age: %.1f years%n", currentAge);
        System.out.printf("Projected FI Age: %.1f years%n", fiAge);
        System.out.printf("Current Net Worth: $%.2f%n", netWorth);
        System.out.printf("Annual Income: $%.2f%n", annualIncome);
        System.out.printf("Savings Rate: %.1f%%%n", savingsRate * 100);
        System.out.printf("Years to FI: %.1f years%n", fiAge - currentAge);
        
        if (detailed) {
            generateDetailedReport(netWorth, annualIncome, savingsRate);
        }
    }
    
    private static void generateDetailedReport(double netWorth, double annualIncome, double savingsRate) {
        System.out.println("\n" + "=".repeat(40));
        System.out.println("DETAILED FINANCIAL BREAKDOWN");
        System.out.println("=".repeat(40));
        
        // Investment allocation
        System.out.println("\nInvestment Allocation:");
        double[] allocations = generateAllocations();
        for (int i = 0; i < CATEGORIES.length; i++) {
            System.out.printf("  %s: %.1f%% ($%.2f)%n", 
                CATEGORIES[i], allocations[i] * 100, netWorth * allocations[i]);
        }
        
        // Monthly breakdown
        System.out.println("\nMonthly Breakdown:");
        double monthlyIncome = annualIncome / 12;
        double monthlySavings = monthlyIncome * savingsRate;
        double monthlyExpenses = monthlyIncome - monthlySavings;
        
        System.out.printf("  Monthly Income: $%.2f%n", monthlyIncome);
        System.out.printf("  Monthly Savings: $%.2f%n", monthlySavings);
        System.out.printf("  Monthly Expenses: $%.2f%n", monthlyExpenses);
        
        // FI calculations
        System.out.println("\nFI Target Calculations:");
        double fiNumber = monthlyExpenses * 12 * 25; // 4% rule
        double currentProgress = (netWorth / fiNumber) * 100;
        
        System.out.printf("  FI Number (25x expenses): $%.2f%n", fiNumber);
        System.out.printf("  Current Progress: %.1f%%%n", currentProgress);
        System.out.printf("  Amount Needed: $%.2f%n", fiNumber - netWorth);
    }
    
    private static double[] generateAllocations() {
        double[] allocations = new double[CATEGORIES.length];
        double total = 0;
        
        // Generate random weights
        for (int i = 0; i < allocations.length; i++) {
            allocations[i] = ThreadLocalRandom.current().nextDouble(0.1, 1.0);
            total += allocations[i];
        }
        
        // Normalize to sum to 1
        for (int i = 0; i < allocations.length; i++) {
            allocations[i] /= total;
        }
        
        return allocations;
    }
    
    private static void saveToFile(String name, boolean detailed) {
        try {
            String filename = "fi-stats-" + name.toLowerCase().replaceAll("\\s+", "-") + 
                             "-" + System.currentTimeMillis() + ".txt";
            
            // Capture output to string first
            ByteArrayOutputStream baos = new ByteArrayOutputStream();
            PrintStream ps = new PrintStream(baos);
            PrintStream old = System.out;
            System.setOut(ps);
            
            generateStats(name, detailed);
            
            System.out.flush();
            System.setOut(old);
            
            // Write to file
            try (FileWriter writer = new FileWriter(filename)) {
                writer.write(baos.toString());
            }
            
            System.out.println("Report saved to: " + filename);
            
        } catch (IOException e) {
            System.err.println("Failed to save file: " + e.getMessage());
        }
    }
}