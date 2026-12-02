#ifndef NOTIFICATION_PANEL_H
#define NOTIFICATION_PANEL_H

#include "Observer.h"
#include <string>
#include <vector>

/**
 * Notification structure to hold alert information
 */
struct Notification {
    std::string stockSymbol;
    double price;
    std::string message;
    
    Notification(const std::string& symbol, double p, const std::string& msg);
};

/**
 * NotificationPanel class - Concrete Observer implementation
 * Represents a UI panel that displays all stock-related notifications
 */
class NotificationPanel : public Observer {
private:
    std::vector<Notification> notifications;
    int maxNotifications;

public:
    /**
     * Constructor
     * @param maxNotifications Maximum number of notifications to keep (default: 10)
     */
    explicit NotificationPanel(int maxNotifications = 10);
    
    /**
     * Display all current notifications
     */
    void displayNotifications() const;
    
    /**
     * Clear all notifications
     */
    void clearNotifications();
    
    /**
     * Get the number of notifications
     * @return Number of notifications
     */
    int getNotificationCount() const;
    
    // Observer interface implementation
    void update(const std::string& stockSymbol, double currentPrice) override;
    std::string getName() const override;
};

#endif // NOTIFICATION_PANEL_H