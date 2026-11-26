#include <gz/sim/System.hh>
#include <gz/sim/Model.hh>
#include <gz/sim/Util.hh>

#include <gz/plugin/Register.hh>

#include <gz/transport/Node.hh>
#include <gz/msgs/pointcloud_packed.pb.h>

#include <memory>

namespace livox_mid360_gz
{

class LivoxMid360Plugin :
    public gz::sim::System,
    public gz::sim::ISystemConfigure,
    public gz::sim::ISystemPostUpdate
{
public:

    void Configure(
        const gz::sim::Entity &entity,
        const std::shared_ptr<const sdf::Element> &sdf,
        gz::sim::EntityComponentManager &ecm,
        gz::sim::EventManager &eventMgr) override
    {
        model_ = gz::sim::Model(entity);

        node_ = std::make_unique<gz::transport::Node>();

        gzmsg << "Livox Mid-360 simulation plugin loaded."
              << std::endl;
    }

    void PostUpdate(
        const gz::sim::UpdateInfo &info,
        const gz::sim::EntityComponentManager &ecm) override
    {
        // Point-cloud generation will be implemented next.
    }

private:

    gz::sim::Model model_;
    std::unique_ptr<gz::transport::Node> node_;
};

} // namespace livox_mid360_gz

GZ_ADD_PLUGIN(
    livox_mid360_gz::LivoxMid360Plugin,
    gz::sim::System,
    livox_mid360_gz::LivoxMid360Plugin::ISystemConfigure,
    livox_mid360_gz::LivoxMid360Plugin::ISystemPostUpdate
)

GZ_ADD_PLUGIN_ALIAS(
    livox_mid360_gz::LivoxMid360Plugin,
    "livox_mid360_gz::LivoxMid360Plugin"
)
