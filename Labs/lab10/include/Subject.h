#ifndef SUBJECT_H
#define SUBJECT_H

#include "Observer.h"
#include <vector>

/**
 * Subject interface - defines the contract for all subjects
 * Subjects maintain a list of observers and notify them of state changes
 */
class Subject {
protected:
    std::vector<Observer*> observers;

public:
    virtual ~Subject() = default;
    
    /**
     * Add an observer to the notification list
     * @param observer The observer to add
     */
    virtual void addObserver(Observer* observer);
    
    /**
     * Remove an observer from the notification list
     * @param observer The observer to remove
     */
    virtual void removeObserver(Observer* observer);
    
    /**
     * Notify all registered observers of a state change
     * @param stockSymbol The symbol of the stock that changed
     * @param currentPrice The new price
     */
    virtual void notifyObservers(const std::string& stockSymbol, double currentPrice);
    
    /**
     * Get the number of registered observers
     * @return Number of observers
     */
    virtual int getObserverCount() const;
};

#endif // SUBJECT_H