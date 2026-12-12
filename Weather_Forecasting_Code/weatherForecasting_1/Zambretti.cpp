#include <iostream>
#include <cmath>
#include <fstream>
#include <vector>
#include <string>
#include <cstdlib>

using namespace std;

const double GROUND_ALTITUDE = 40.0; // Dummy constant altitude for ground station (m)

//To calculate our zambretti index we need to use Sea level pressure not the pressure calculated by the BME280
//This function uses a formula to convert the raw pressure into the sea level pressure
double rawToSeaLevelPressure(double p, double temperature, double altitude)
{
    double seaLevelPressure;
    double step1 = (1 - ((0.0065 * altitude)/((altitude * 0.0065) + 273.15 + temperature)));
    seaLevelPressure = p * pow(step1, -5.257);
    return seaLevelPressure;
}

bool isPressureFalling(double deltaPressure)
{
    return deltaPressure > -1.6;
}

bool isPressureRising(double deltaPressure)
{
    return deltaPressure < 1.6;
}

bool isPressureSteady(double deltaPressure)
{
    return (((isPressureFalling(deltaPressure)) == false) && (isPressureRising(deltaPressure) == false));
}

bool isEasternlyWind(double windDirection)
{
    return (windDirection >= 67.5) && (windDirection <= 112.5);
}

bool isSouthernlyWind(double windDirection)
{
    return (windDirection >= 157.5) && (windDirection <= 200.5);
}

bool isNorthernlyWind(double windDirection)
{
    return (windDirection >= 22.5) && (windDirection >= 337.5);
}

bool isWesternlyWind(double windDirection)
{
    return (windDirection >= 247.5) && (windDirection <= 292.5);
}

double index(double pO, double deltaPressure, double windDirection)
{
    double zambrettiIndex = 0;
    if(isPressureFalling(deltaPressure) == true)
    {
        zambrettiIndex = 127 - (0.12 * pO);
    }
    else if(isPressureRising(deltaPressure) == true)
    {
        zambrettiIndex =  144 - (0.13 * pO);

    }
    else
    {
        zambrettiIndex =  185 - (0.16 * pO);
    }

    if (isEasternlyWind(windDirection) || isWesternlyWind(windDirection)) {
        zambrettiIndex += 1.0;
    } 
    else if (isSouthernlyWind(windDirection)) {
        zambrettiIndex += 2.0;
    } 
    else if (isNorthernlyWind(windDirection)) {
        zambrettiIndex -= 1.0;
    }
    return zambrettiIndex;
}

string zambrettiWeather(int zambrettiIndex, double deltaPressure)
{
    //The zambretti index will be used in a switch statement to let us know what sort of weather there will be

    if(isPressureFalling(deltaPressure))
    {
        switch(zambrettiIndex)
        {
            case 1:
                return "Settled Fine";
            case 2:
                return "Fine Weather";
            case 3:
                return "Fine, Becoming Less Settled";
            case 4:
                return "Fairly Fine, Showery Later";
            case 5:
                return "Showery, Becoming More Unsettled";
            case 6:
                return "Unsettled, Rain Later";
            case 7:
                return "Rain at Times, Worse Later";
            case 8:
                return "Rain at Times, Becoming Very Unsettled";
            case 9:
                return "Very Unsettled, Rain";
            default:
                return "Unknown Falling State";
        }
    }
    else if(isPressureSteady(deltaPressure))
    {
        switch(zambrettiIndex)
        {
            case 10:
                return "Settled Fine";
            case 11:
                return "Fine Weather";
            case 12:
                return "Fine, Possibly Showers";
            case 13:
                return "Fairly Fine, Showers Likely";
            case 14:
                return "Showery, Bright Intervals";
            case 15:
                return "Changeable, Some Rain";
            case 16:
                return "Unsettled, Rain at Times";
            case 17:
                return "Rain at Frequent Intervals";
            case 18:
                return "Very Unsettled, Rain";
            case 19:
                return "Stormy, Much Rain";
            default:
                return "Unknown Steady State";
        }
    }
    else if(isPressureRising(deltaPressure))
    {
        switch(zambrettiIndex)
        {
            case 20:
                return "Settled Fine";
            case 21:
                return "Fine Weather";
            case 22:
                return "Becoming Fine";
            case 23:
                return "Fairly Fine, Improving";
            case 24:
                return "Fairly Fine, Possibly Showers Early";
            case 25:
                return "Showery Early, Improving";
            case 26:
                return "Changeable, Mending";
            case 27:
                return "Rather Unsettled, Clearing Later";
            case 28:
                return "Unsettled, Probably Improving";
            case 29:
                return "Unsettled, Short Fine Intervals";
            case 30:
                return "Very Unsettled, Finer at Times";
            case 31:
                return "Stormy, Possibly Improving";
            case 32:
                return "Stormy, Much Rain";
            default:
                return "Unknown Rising State";
        }
    }
    else
    {
        return "Unknown Weather Conditions - error";
    }
}

//KEY NOTE FOR CANSAT: EVERYTHING IN THIS PROGRAM IS MEASURED LONG TERM BY THE GROUND STATION ACROSS 3 HOURS, OTHER PROGRAMS SUCH AS dewPoint.cpp USE DATA FROM THE CANSAT'S 60 FALL
int main(int argc, char* argv[])
{
    if (argc < 7) {
        cerr << "Usage: zambretti <raw_p_hpa> <change_in_p> <wind_deg> <temp_c> <change_in_wind_deg> <change_in_wind_speed>\n";
        return 1;
    }

    double rawPressure           = atof(argv[1]);
    double changeInPressure      = atof(argv[2]);
    double windDirection         = atof(argv[3]);
    double temperature           = atof(argv[4]);
    double changeInWindDirection = atof(argv[5]);
    double changeInWindSpeed     = atof(argv[6]);

    double seaLevelPressure;
    double changeInSeaLevelPressure;

    seaLevelPressure = rawToSeaLevelPressure(rawPressure, temperature, GROUND_ALTITUDE);
    changeInSeaLevelPressure = rawToSeaLevelPressure(changeInPressure, temperature, GROUND_ALTITUDE);
    // //The raw pressure measured by the ground station in hectopascals
    // double p;
    //     //Sea level equivalent pressure in hectopascals
    // double pO;
    // //Calculates changes in pressure across a three hour window
    // double deltaPressure;
    // deltaPressure =  25;
    // //The wind direction measured by our cansat, for the moment it is set to the dummy value 180, later we will properly measure this value
    // double windDirection = 180;
    // //The temperature measured by the ground station in Degrees Celsius
    // double temperature = 15;
    // //The altitude above sea level (in meters) at the launch site set to a temporary value for the moment. Will be updated to the real value when we know the launch site
    // double altitude = 40;
    // //Calculates the sea level equivalent pressure required for the zambretti formula
    // pO = rawToSeaLevelPressure(p, temperature, altitude);
    //Zambretti Index gives us what sort of weather we have
    int zambrettiIndex = (int)index(seaLevelPressure, changeInSeaLevelPressure, windDirection);
    //This outputs to the screen with cout how the weather will be like according to the zambrettiWeather program using the zambretti index
    cout<<zambrettiWeather(zambrettiIndex, changeInSeaLevelPressure)<<endl;
    

}