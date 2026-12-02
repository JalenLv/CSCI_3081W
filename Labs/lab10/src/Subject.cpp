#include "../include/Subject.h"

void Subject::addObserver(Observer* observer) { observers.push_back(observer); }

void Subject::removeObserver(Observer* observer) {
    auto it = std::find(observers.begin(), observers.end(), observer);
    if (it != observers.end()) observers.erase(it);
}

void Subject::notifyObservers(const std::string& stockSymbol, double currentPrice) {
    for (auto observer : observers)
        observer->update(stockSymbol, currentPrice);
}

int Subject::getObserverCount() const {
    return observers.size();
}
