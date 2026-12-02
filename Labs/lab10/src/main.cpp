#include "../include/Stock.h"
#include "../include/User.h"
#include "../include/NotificationPanel.h"
#include <iostream>
#include <thread>
#include <chrono>
#include <random>

int main() {
    std::cout << "=== Observer Pattern Demonstration ===" << std::endl;
    std::cout << "This program demonstrates the Observer pattern with stocks and users." << std::endl;
    std::cout << std::endl;
    
    // Create stocks (Subjects)
    Stock* appleStock = new Stock("AAPL", 150.00);
    Stock* teslaStock = new Stock("TSLA", 200.00);
    Stock* googleStock = new Stock("GOOGL", 2500.00);
    
    // Create observers
    User* alice = new User("Alice");
    User* bob = new User("Bob");
    User* charlie = new User("Charlie");
    NotificationPanel* panel = new NotificationPanel(10);
    
    std::cout << "Created stocks:" << std::endl;
    std::cout << "  AAPL: $" << appleStock->getCurrentPrice() << std::endl;
    std::cout << "  TSLA: $" << teslaStock->getCurrentPrice() << std::endl;
    std::cout << "  GOOGL: $" << googleStock->getCurrentPrice() << std::endl;
    std::cout << "Created users: Alice, Bob, Charlie, and a NotificationPanel" << std::endl;
    std::cout << std::endl;
    
    // Set up alerts for different stocks
    alice->setAlertThreshold("AAPL", 140.00);
    alice->setAlertThreshold("TSLA", 180.00);
    
    bob->setAlertThreshold("AAPL", 130.00);
    bob->setAlertThreshold("GOOGL", 2400.00);
    
    charlie->setAlertThreshold("TSLA", 190.00);
    charlie->setAlertThreshold("GOOGL", 2450.00);
    
    std::cout << std::endl;
    
    // Register observers with all stocks
    appleStock->addObserver(alice);
    appleStock->addObserver(bob);
    appleStock->addObserver(panel);
    
    teslaStock->addObserver(alice);
    teslaStock->addObserver(charlie);
    teslaStock->addObserver(panel);
    
    googleStock->addObserver(bob);
    googleStock->addObserver(charlie);
    googleStock->addObserver(panel);
    
    std::cout << "Registered observers:" << std::endl;
    std::cout << "  AAPL: " << appleStock->getObserverCount() << " observers" << std::endl;
    std::cout << "  TSLA: " << teslaStock->getObserverCount() << " observers" << std::endl;
    std::cout << "  GOOGL: " << googleStock->getObserverCount() << " observers" << std::endl;
    std::cout << std::endl;
    
    // Live price simulation
    std::cout << "=== Live Stock Price Simulation ===" << std::endl;
    std::cout << "Watch the Observer pattern in action! (Press Ctrl+C to stop)" << std::endl;
    std::cout << std::endl;
    
    // Set up random number generation
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_real_distribution<> aaplDis(100.0, 200.0); // AAPL: $100-$200
    std::uniform_real_distribution<> tslaDis(150.0, 250.0); // TSLA: $150-$250
    std::uniform_real_distribution<> googlDis(2300.0, 2700.0); // GOOGL: $2300-$2700
    std::uniform_int_distribution<> stockChoice(0, 2); // Choose which stock to update
    
    Stock* stocks[] = {appleStock, teslaStock, googleStock};
    std::string symbols[] = {"AAPL", "TSLA", "GOOGL"};
    
    int updateCount = 0;
    while (true) {
        // Randomly choose which stock to update
        int chosen = stockChoice(gen);
        Stock* currentStock = stocks[chosen];
        std::string symbol = symbols[chosen];
        
        // Generate appropriate random price for the chosen stock
        double newPrice;
        if (chosen == 0) {
            newPrice = aaplDis(gen); // AAPL
        } else if (chosen == 1) {
            newPrice = tslaDis(gen); // TSLA
        } else {
            newPrice = googlDis(gen); // GOOGL
        }
        
        std::cout << "\n--- Update #" << (++updateCount) << " ---" << std::endl;
        std::cout << "Setting " << symbol << " price to $" << std::fixed << std::setprecision(2) << newPrice << std::endl;
        
        // Set the new price (this will trigger observer notifications)
        currentStock->setPrice(newPrice);

        // Verify the current price (delete this line after testing Milestone 2 to make output cleaner)
        std::cout << symbol << " current price is now $" << std::fixed << std::setprecision(2) << currentStock->getCurrentPrice() << std::endl;

        // Sleep for 1 second so users can see the notifications
        std::this_thread::sleep_for(std::chrono::seconds(1));
        
        // Every 10 updates, show the notification panel
        if (updateCount % 10 == 0) {
            std::cout << "\n--- Notification Panel Status ---" << std::endl;
            panel->displayNotifications();
        }
        
        // After 5 updates, demonstrate removing an observer
        if (updateCount == 5) {
            std::cout << "\n=== Removing Alice from AAPL observers ===" << std::endl;
            appleStock->removeObserver(alice);
            std::cout << "Alice removed from AAPL. Now " << appleStock->getObserverCount() << " observers." << std::endl;
        }
        
        // After 15 updates, remove Charlie from TSLA
        if (updateCount == 15) {
            std::cout << "\n=== Removing Charlie from TSLA observers ===" << std::endl;
            teslaStock->removeObserver(charlie);
            std::cout << "Charlie removed from TSLA. Now " << teslaStock->getObserverCount() << " observers." << std::endl;
        }
    }
    
    // Clean up
    delete appleStock;
    delete teslaStock;
    delete googleStock;
    delete alice;
    delete bob;
    delete charlie;
    delete panel;
    
    std::cout << "\n=== Program Complete ===" << std::endl;
    
    return 0;
}