#include <iostream>
#include <string>
#include <cmath>


using namespace std;

void calculateEkmanWind(double synopticDirDeg, double synopticSpeedMs, string stability, string roughness, double& surfaceDirDeg, double& surfaceSpeedMs, double& totalBackingDeg) 
{
    double baseBackingAngle = 0.0;
    double speedRatio = 1.0;
    
    // 1. Set base turning angle and speed reduction from pre-calculated stability
    if (stability == "unstable") 
    {
        baseBackingAngle = 15.0;
        speedRatio = 0.85;
    } else if (stability == "conditionally unstable") 
    {
        baseBackingAngle = 22.0;
        speedRatio = 0.70;
    } else
    { // "stable"
        baseBackingAngle = 32.0;
        speedRatio = 0.45;
    }

    // 2. Adjust for ground friction / surface roughness
    double roughnessAngleOffset = 0.0;
    double roughnessSpeedFactor = 1.0;

    if (roughness == "seaSmooth") 
    {
        roughnessAngleOffset = -5.0;
        roughnessSpeedFactor = 1.05;
    } else if (roughness == "openPlain") 
    {
        roughnessAngleOffset = 0.0;
        roughnessSpeedFactor = 1.00;
    } else if (roughness == "cropsHedges") 
    {
        roughnessAngleOffset = 4.0;
        roughnessSpeedFactor = 0.90;
    } else if (roughness == "forestUrban")
    {
        roughnessAngleOffset = 8.0;
        roughnessSpeedFactor = 0.75;
    }

    // 3. Calculate final backing angle directly (no clamping needed)
    totalBackingDeg = baseBackingAngle + roughnessAngleOffset;

    // 4. Northern Hemisphere backing: subtract angle counterclockwise and wrap 0-359 deg
    surfaceDirDeg = fmod(synopticDirDeg - totalBackingDeg + 360.0, 360.0);
    if (surfaceDirDeg < 0.0) 
    {
        surfaceDirDeg += 360.0;
    }

    // 5. Calculate final surface wind speed
    surfaceSpeedMs = synopticSpeedMs * speedRatio * roughnessSpeedFactor;
}

int main(int argc, char* argv[])
{
    if (argc < 5) {
        cerr << "Usage: eckman <synoptic_dir_deg> <synoptic_speed_ms> <stability_label> <terrain_roughness>\n";
        return 1;
    }

    double synopticDir   = atof(argv[1]);
    double synopticSpeed = atof(argv[2]);
    string stability     = argv[3];
    string terrain       = argv[4];

    double surfaceDir   = 0.0;
    double surfaceSpeed = 0.0;
    double totalBacking = 0.0;

    calculateEkmanWind(synopticDir, synopticSpeed, stability, terrain, surfaceDir, surfaceSpeed, totalBacking);


    cout << "Synoptic Wind : " << synopticSpeed << " m/s at " << synopticDir << " deg\n";
    cout << "Ekman Backing : " << totalBacking << " deg counterclockwise\n";
    cout << "Surface Wind  : " << surfaceSpeed << " m/s at " << surfaceDir << " deg\n";

    return 0;
}
