#include "../include/NotificationPanel.h"
#include <iostream>
#include <iomanip>

Notification::Notification(const std::string& symbol, double p, const std::string& msg)
    : stockSymbol(symbol), price(p), message(msg) {
}

NotificationPanel::NotificationPanel(int maxNotifications) 
    : maxNotifications(maxNotifications) {
}

void NotificationPanel::displayNotifications() const {
    if (notifications.empty()) {
        std::cout << "\nNo notifications yet." << std::endl;
        return;
    }
    
    std::cout << "\n" << std::string(50, '=') << std::endl;
    std::cout << "            NOTIFICATION PANEL            " << std::endl;
    std::cout << std::string(50, '=') << std::endl;
    
    std::cout << std::left << std::setw(8) << "SYMBOL" 
              << std::setw(10) << "PRICE" 
              << "MESSAGE" << std::endl;
    std::cout << std::string(50, '-') << std::endl;
    
    for (int i = 0; i < (int)notifications.size(); i++) {
        std::cout << std::left << std::setw(8) << notifications[i].stockSymbol
                  << "$" << std::setw(9) << std::fixed << std::setprecision(2) << notifications[i].price
                  << notifications[i].message << std::endl;
    }
    std::cout << std::string(50, '=') << std::endl;
}

void NotificationPanel::clearNotifications() {
    notifications.clear();
}

int NotificationPanel::getNotificationCount() const {
    return notifications.size();
}

void NotificationPanel::update(const std::string& stockSymbol, double currentPrice) {
    std::string message = "Price updated";
    notifications.push_back(Notification(stockSymbol, currentPrice, message));
    while (notifications.size() > (size_t)maxNotifications)
        notifications.erase(notifications.begin());
    std::cout << "[NOTIFICATION PANEL] " << stockSymbol << " price updated to $"
              << std::fixed << std::setprecision(2) << currentPrice << std::endl;
}

std::string NotificationPanel::getName() const {
    return "NotificationPanel";
}
