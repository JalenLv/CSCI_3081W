#include "../include/User.h"
#include <iostream>
#include <iomanip>

User::User(const std::string& name) : userName(name) {
}

void User::setAlertThreshold(const std::string& stockSymbol, double threshold) {
    alertThresholds[stockSymbol] = threshold;
    
    std::cout << "[" << userName << "] Alert set for " << stockSymbol 
              << " at $" << std::fixed << std::setprecision(2) << threshold << std::endl;
}

double User::getThreshold(const std::string& stockSymbol) const {
    if (alertThresholds.find(stockSymbol) != alertThresholds.end()) {
        return alertThresholds.at(stockSymbol);
    }
    return -1.0;  // No threshold set
}

bool User::hasAlert(const std::string& stockSymbol) const {
    return alertThresholds.find(stockSymbol) != alertThresholds.end();
}

void User::update(const std::string& stockSymbol, double currentPrice) {
    if (!hasAlert(stockSymbol))
        return; // No alert set for this stock
    
    double threshold = getThreshold(stockSymbol);
    if (currentPrice <= threshold) 
        std::cout << "  [ALERT - " << userName << "] " << stockSymbol << " dropped to $"
                  << std::fixed << std::setprecision(2) << currentPrice << " (threshold: $"
                  << std::fixed << std::setprecision(2) << threshold << ")" << std::endl;
}

std::string User::getName() const {
    return userName;
}
