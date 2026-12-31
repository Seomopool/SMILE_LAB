// NanoEye optical coupon, millimetres. Active plane z=0, scene toward +z.
// Check package height, spacing and PCB fit before adding a mount.
n=8; // set 4 for V1
pitch=3.3;
depth=8;
gap=0.5; // assumed active plane to rear face, measure with spacer
opening=2.4;
rear=2.4;
front_pitch=pitch+depth*1.2/n;
wall=1.0;
size=(n-1)*front_pitch+opening+2*wall;
module face(i,j,z,width){
    p=pitch+z*1.2/n;
    translate([i*p,j*p,z]) cube([width,width,0.002],center=true);
}
difference(){
    translate([0,0,(gap+depth)/2]) cube([size,size,depth-gap],center=true);
    for(i=[-(n-1)/2:1:(n-1)/2],j=[-(n-1)/2:1:(n-1)/2])
        hull(){
            face(i,j,gap-0.01,rear);
            face(i,j,depth+0.01,opening);
        }
}
