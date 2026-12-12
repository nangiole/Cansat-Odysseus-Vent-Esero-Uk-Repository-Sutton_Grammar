#include <iostream>
#include <cmath>
#include <cstdlib>
#include <string>
#include <algorithm>

using namespace std;

double dewPointCalculator(double relativeHumidity, double temperature)
{
    double safeHumidity = max(1.0, min(100.0, relativeHumidity));
    double dewpointFactor = ((17.27 * temperature) / (237.7 + temperature)) + log(safeHumidity / 100.0);
    return (237.7 * dewpointFactor) / (17.27 - dewpointFactor);
}

double environmentalLapseRate(double changeInTemperature, double changeInAltitude)
{
    if (abs(changeInAltitude) < 1.0) {
        return 6.5;
    }
    double lapseRatePerMetre = -(changeInTemperature / changeInAltitude);
    return 1000.0 * lapseRatePerMetre;
}

double cloudBaseLevel(double temperature, double dewPoint)
{
    return max(0.0, 125.0 * (temperature - dewPoint));
}

int calculateStabilityIndex(double elr)
{
    const double MALR = 6.0;
    const double DALR = 9.8;

    double lapseRatePercentage = ((elr - MALR) / (DALR - MALR)) * 100.0;

    if (lapseRatePercentage < 0.0) {
        return 1;
    } else if (lapseRatePercentage < 50.0) {
        return 2;
    } else if (lapseRatePercentage == 50.0) {
        return 3;
    } else if (lapseRatePercentage < 100.0) {
        return 4;
    } else if (lapseRatePercentage == 100.0) {
        return 5;
    } else {
        return 6;
    }
}

string stabilityCategory(int stabilityIndex)
{
    if (stabilityIndex <= 2) {
        return "stable";
    } else if (stabilityIndex <= 4) {
        return "conditionallyUnstable";
    } else {
        return "unstable";
    }
}

int main(int argc, char* argv[])
{
    if (argc < 5) {
        cerr << "Usage: dewPoint <cansat_temp> <cansat_rh> <change_in_temp> <change_in_altitude>\n";
        return 1;
    }

    double cansatTemperature      = atof(argv[1]);
    double cansatRelativeHumidity = atof(argv[2]);
    double changeInTemperature    = atof(argv[3]);
    double changeInAltitude       = atof(argv[4]);

    double dewPoint     = dewPointCalculator(cansatRelativeHumidity, cansatTemperature);
    double cloudLevel   = cloudBaseLevel(cansatTemperature, dewPoint);
    double elr          = environmentalLapseRate(changeInTemperature, changeInAltitude);
    int stabilityIndex  = calculateStabilityIndex(elr);
    string stability    = stabilityCategory(stabilityIndex);

    cout << "{"
         << "\"dew_point\": " << dewPoint << ", "
         << "\"cloud_base\": " << cloudLevel << ", "
         << "\"elr\": " << elr << ", "
         << "\"stability_index\": " << stabilityIndex << ", "
         << "\"stability_label\": \"" << stability << "\""
         << "}" << endl;

    return 0;
}